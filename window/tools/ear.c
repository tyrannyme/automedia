// A sound card that nobody hears, for tests: it is put before libasound (LD_PRELOAD), takes 40 ms ahead like the real one,
// and plays in real time. What would be heard goes to $EAR_OUT.raw (stereo, 16 bit, 48 kHz); $EAR_OUT.when has a line
// "SAMPLE NANOSECONDS" for each time it began: the sample of the file, and when it was heard, by the monotonic clock.
#include <errno.h>
#include <pthread.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
enum { ROOM = 1920, PREPARED = 2, RUNNING = 3, XRUN = 4, SETUP = 1, DRAINING = 5 };
// The programs it starts have a sound card of their own to look for.
__attribute__((constructor)) static void alone(void) { unsetenv("LD_PRELOAD"); }
static int state, channels, rate;
static uint64_t wrote, began, all;
static FILE *raw, *when;
static uint64_t now(void) {
  struct timespec t;
  clock_gettime(CLOCK_MONOTONIC, &t);
  return t.tv_sec * 1000000000ull + t.tv_nsec;
}
static uint64_t played(void) {
  if (state != RUNNING && state != DRAINING)
    return state == PREPARED ? 0 : wrote;
  uint64_t n = (now() - began) * rate / 1000000000ull;
  if (n >= wrote) {
    n = wrote;
    state = state == DRAINING ? SETUP : XRUN;
  }
  return n;
}
static void begin(void) {
  began = now();
  state = RUNNING;
  fprintf(when, "%llu %llu\n", (unsigned long long)(all - wrote), (unsigned long long)began);
  fflush(when);
}
int snd_pcm_open(void **p, const char *name, int stream, int mode) {
  (void)name, (void)stream, (void)mode;
  char path[4096];
  const char *out = getenv("EAR_OUT");
  if (!out)
    return -ENODEV;
  if (!raw) {
    snprintf(path, sizeof path, "%s.raw", out);
    raw = fopen(path, "wb");
    snprintf(path, sizeof path, "%s.when", out);
    when = fopen(path, "w");
  }
  *p = &state;
  return raw && when ? 0 : -ENODEV;
}
int snd_pcm_set_params(void *p, int format, int access, unsigned c, unsigned r, int soft, unsigned latency) {
  (void)p, (void)format, (void)access, (void)soft, (void)latency;
  channels = c, rate = r, wrote = 0, state = PREPARED;
  return 0;
}
long snd_pcm_writei(void *p, const short *data, unsigned long n) {
  (void)p;
  uint64_t gone = played();
  if (state == XRUN)
    return -EPIPE;
  uint64_t room = ROOM - (wrote - gone);
  if (n > room)
    n = room;
  if (!n)
    return -EAGAIN;
  for (unsigned long i = 0; i < n; i++) {
    short two[2] = {data[i * channels], data[i * channels + (channels > 1)]};
    fwrite(two, 2, 2, raw);
  }
  wrote += n, all += n;
  if (state == PREPARED && wrote >= ROOM)
    begin();
  return n;
}
int snd_pcm_delay(void *p, long *delay) {
  (void)p;
  uint64_t gone = played();
  if (state == XRUN)
    return -EPIPE;
  *delay = wrote - gone;
  return 0;
}
int snd_pcm_state(void *p) {
  (void)p;
  played();
  return state;
}
int snd_pcm_drain(void *p) {
  (void)p;
  if (state == PREPARED)
    begin();
  if (state == RUNNING)
    state = DRAINING;
  played();
  return state == SETUP ? 0 : -EAGAIN;
}
int snd_pcm_recover(void *p, int error, int silent) {
  (void)p, (void)silent;
  if (error != -EPIPE)
    return error;
  fprintf(when, "# ran dry\n");
  wrote = 0, state = PREPARED;
  return 0;
}
int snd_pcm_drop(void *p) {
  (void)p;
  // what was not heard any more is not in the file
  uint64_t gone = played(), rest = wrote - gone;
  if (rest && !fseek(raw, -(long)rest * 4, SEEK_CUR))
    all -= rest;
  state = SETUP;
  return 0;
}
int snd_pcm_close(void *p) {
  (void)p;
  fflush(raw);
  return 0;
}
