import path from "node:path";
import { copyFile, rename } from "node:fs/promises";
import { AppError } from "@shared/errors.ts";
import {
  exportExpectsAudio,
  exportNeedsQuality,
  isAudioExportFormat,
  isVideoExportFormat,
} from "@shared/media.ts";
import type { ExportFormat, StartExportInput } from "@shared/schemas.ts";
import { exportFileName } from "@shared/export-name.ts";
import { createId, ensureDir, pathExists, removeFile } from "./fs.ts";
import { captureAudio, capturePng, captureStillSequence, captureVideo } from "./export-capture.ts";
import { compositionExportUrl, resolveLoopbackUrl, type LoopbackUrlSource } from "./loopback.ts";
import type { RenderPool } from "./render-pool.ts";
import type { CompositionStore } from "./store.ts";
import { validateComposition } from "./validate.ts";
import { recordExportFile, verifyAudio, verifyVideo } from "./export-verify.ts";

export type ExportPhase =
  | "queued"
  | "loading"
  | "probing"
  | "capturing"
  | "encoding"
  | "verifying"
  | "completed"
  | "canceled"
  | "failed";

export type ExportJob = {
  id: string;
  compositionId: string;
  format: ExportFormat;
  phase: ExportPhase;
  quality?: number;
  timeSeconds?: number;
  /** While capturing GIF, WebP, MP4, or WebM: frames captured so far, of `frames`. */
  frame?: number;
  frames?: number;
  contentUrl?: string;
  /** The file in the composition's exports/. */
  outputPath?: string;
  /** Where the caller asked for a copy. Written before the job completes. */
  path?: string;
  error?: { code: string; message: string };
};

/** Capture progress changes every frame; listeners hear of it this often at most. */
const progressIntervalMs = 250;

/** Finished jobs kept for get_export once the engine has run for a long time. */
const keptJobs = 500;

/**
 * Exports run in the pool's heavy slots, several at once, taken from each
 * owner in turn. An owner is one agent connection, or the studio.
 */
export class ExportQueue {
  private readonly jobs = new Map<string, ExportJob>();
  private canceled = new Set<string>();
  private readonly reservedPaths = new Set<string>();

  constructor(
    private readonly store: CompositionStore,
    private readonly pool: RenderPool,
    private readonly onChange: (job: ExportJob) => void,
    private readonly loopbackUrl?: LoopbackUrlSource,
  ) {}

  get(id: string): ExportJob {
    const job = this.jobs.get(id);
    if (!job) {
      throw new AppError("not_found", `export ${id} does not exist`);
    }
    return job;
  }

  listJobs(): ExportJob[] {
    return [...this.jobs.values()];
  }

  async start(input: StartExportInput, owner = "engine"): Promise<ExportJob> {
    if (!exportNeedsQuality(input.format) && input.quality !== undefined) {
      throw new AppError("invalid_export", `${input.format} does not take a quality number`);
    }
    if (input.format !== "png" && input.timeSeconds !== undefined) {
      throw new AppError("invalid_export", "timeSeconds is PNG-only");
    }
    if (input.path !== undefined && !path.isAbsolute(input.path)) {
      throw new AppError("invalid_export", "path must be absolute");
    }
    const composition = await this.store.get(input.compositionId);
    if (
      isVideoExportFormat(input.format) &&
      (composition.width % 2 !== 0 || composition.height % 2 !== 0)
    ) {
      throw new AppError("odd_dimensions", "MP4 and WebM need even width and height");
    }
    const media = await this.store.getMedia(input.compositionId);
    if (isAudioExportFormat(input.format) && !exportExpectsAudio(media.tracks)) {
      throw new AppError(
        "invalid_export",
        "audio export needs an unmuted audio, video, or music track",
      );
    }
    const validation = await validateComposition(
      this.pool,
      composition,
      media,
      this.loopbackUrl,
      owner,
    );
    if (!validation.ok) {
      throw new AppError(
        "validate_failed",
        validation.issues.map((issue) => issue.message).join("; "),
      );
    }
    const job: ExportJob = {
      id: createId("j"),
      compositionId: input.compositionId,
      format: input.format,
      phase: "queued",
    };
    if (input.quality !== undefined) {
      job.quality = input.quality;
    }
    if (input.timeSeconds !== undefined) {
      job.timeSeconds = input.timeSeconds;
    }
    if (input.path !== undefined) {
      job.path = input.path;
    }
    this.jobs.set(job.id, job);
    this.forgetOldJobs();
    this.onChange(job);
    void this.enqueue(job, owner);
    return job;
  }

  cancel(id: string): ExportJob {
    const job = this.get(id);
    if (job.phase === "completed") {
      throw new AppError("invalid_export", "completed export cannot be canceled");
    }
    this.canceled.add(id);
    job.phase = "canceled";
    if (job.outputPath) {
      const tempPath = `${job.outputPath}.automedia-tmp.${job.format}`;
      void removeFile(job.outputPath).catch(() => {
        console.error("failed to remove canceled export");
      });
      void removeFile(tempPath).catch(() => {
        console.error("failed to remove canceled export temp");
      });
    }
    this.onChange(job);
    return job;
  }

  /** Settles once the job has completed, failed, or been canceled. */
  private async enqueue(job: ExportJob, owner: string): Promise<void> {
    await this.pool.heavy.run(owner, async () => {
      if (this.canceled.has(job.id)) return;
      try {
        await this.run(job);
      } catch (error) {
        if (this.canceled.has(job.id)) return;
        job.phase = "failed";
        job.error =
          error instanceof AppError
            ? { code: error.code, message: error.message }
            : {
                code: "export_failed",
                message: error instanceof Error ? error.message : "export failed",
              };
        this.onChange(job);
      }
    });
  }

  private forgetOldJobs(): void {
    for (const [id, job] of this.jobs) {
      if (this.jobs.size <= keptJobs) return;
      if (job.phase === "completed" || job.phase === "failed" || job.phase === "canceled") {
        this.jobs.delete(id);
        this.canceled.delete(id);
      }
    }
  }

  private assertActive(job: ExportJob): void {
    if (this.canceled.has(job.id)) {
      throw new AppError("canceled", "export canceled");
    }
  }

  private async run(job: ExportJob): Promise<void> {
    let tempPath: string | undefined;
    let finalPath: string | undefined;
    const isCanceled = () => this.canceled.has(job.id);
    this.setPhase(job, "loading");
    const composition = await this.store.get(job.compositionId);
    const media = await this.store.getMedia(job.compositionId);
    this.setPhase(job, "probing");
    this.assertActive(job);
    if (job.format === "mp4" && composition.background === "transparent") {
      throw new AppError(
        "opaque_background_required",
        "MP4 requires an opaque background. Export WebM to keep transparency.",
      );
    }
    const exportsDir = path.join(this.store.compositionDir(job.compositionId), "exports");
    await ensureDir(exportsDir);
    finalPath = await this.claimOutputPath(exportsDir, composition, job);
    tempPath = `${finalPath}.automedia-tmp.${job.format}`;
    job.outputPath = finalPath;
    try {
      this.setPhase(job, "capturing");
      if (job.format === "png") {
        await capturePng(
          this.pool,
          composition,
          job.timeSeconds ?? 0,
          tempPath,
          isCanceled,
          this.loopbackUrl,
        );
      } else if (job.format === "gif" || job.format === "webp") {
        await captureStillSequence(
          this.pool,
          composition,
          job,
          tempPath,
          isCanceled,
          () => this.setPhase(job, "encoding"),
          this.loopbackUrl,
          this.progress(job),
        );
      } else if (isAudioExportFormat(job.format)) {
        await captureAudio(
          this.pool,
          this.store,
          composition,
          media.tracks,
          job,
          tempPath,
          isCanceled,
          () => this.setPhase(job, "encoding"),
          this.loopbackUrl,
        );
      } else {
        await captureVideo(
          this.pool,
          this.store,
          composition,
          media.tracks,
          job,
          tempPath,
          isCanceled,
          () => this.setPhase(job, "encoding"),
          this.loopbackUrl,
          this.progress(job),
        );
      }

      this.setPhase(job, "verifying");
      this.assertActive(job);
      if (!(await pathExists(tempPath))) {
        throw new AppError("verify_failed", "export output was not created");
      }
      if (isVideoExportFormat(job.format)) {
        await verifyVideo(tempPath, composition, exportExpectsAudio(media.tracks), job.format);
      } else if (isAudioExportFormat(job.format)) {
        await verifyAudio(tempPath, composition, job.format);
      }
      this.assertActive(job);
      await rename(tempPath, finalPath);
      tempPath = undefined;
      await recordExportFile(exportsDir, path.basename(finalPath), job.id);
      this.assertActive(job);
      if (job.path) {
        await ensureDir(path.dirname(job.path));
        await copyFile(finalPath, job.path);
      }
      job.phase = "completed";
      job.contentUrl = compositionExportUrl(
        resolveLoopbackUrl(this.loopbackUrl),
        job.compositionId,
        job.id,
      );
      this.onChange(job);
    } finally {
      if (isCanceled()) {
        await Promise.all([
          tempPath ? removeFile(tempPath) : Promise.resolve(),
          finalPath ? removeFile(finalPath) : Promise.resolve(),
        ]);
      } else if (tempPath) {
        await removeFile(tempPath);
      }
      if (finalPath) this.reservedPaths.delete(finalPath);
    }
  }

  /** Names the file after the project (`four-chords.mp4`, `four-chords-f79.png`), never reusing a name on disk or in flight. */
  private async claimOutputPath(
    exportsDir: string,
    composition: { name: string; fps: number },
    job: ExportJob,
  ): Promise<string> {
    const frame =
      job.format === "png" ? Math.round((job.timeSeconds ?? 0) * composition.fps) : undefined;
    for (let copy = 1; ; copy += 1) {
      const candidate = path.join(
        exportsDir,
        exportFileName(composition.name, job.format, { frame, copy }),
      );
      if (this.reservedPaths.has(candidate) || (await pathExists(candidate))) continue;
      this.reservedPaths.add(candidate);
      return candidate;
    }
  }

  /** Records frames captured on the job, which get_export reports. */
  private progress(job: ExportJob): (frame: number, frames: number) => void {
    let notifiedAt = 0;
    return (frame, frames) => {
      if (this.canceled.has(job.id)) return;
      job.frame = frame;
      job.frames = frames;
      const now = Date.now();
      if (frame === frames || now - notifiedAt >= progressIntervalMs) {
        notifiedAt = now;
        this.onChange(job);
      }
    };
  }

  private setPhase(job: ExportJob, phase: ExportPhase): void {
    this.assertActive(job);
    job.phase = phase;
    this.onChange(job);
  }
}

export { exportFileExists, listExports, verifyAudio, verifyVideo } from "./export-verify.ts";
export { exportFileName };
