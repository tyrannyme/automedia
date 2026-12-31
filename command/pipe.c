// Chromium reserves descriptors 3 and 4 for DevTools. Process.spawn_io
// exposes only the three standard streams. Keep all protocol logic in Blood.
#define _GNU_SOURCE
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#ifdef _WIN32
#include <windows.h>
typedef struct {
  HANDLE process, in, out;
} Pipe;
#else
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <signal.h>
#include <spawn.h>
#include <sys/socket.h>
#include <sys/wait.h>
#include <unistd.h>
extern char **environ;
typedef struct {
  pid_t process;
  int in, out;
} Pipe;
#endif

#define FLAGS                                                                  \
  "--remote-debugging-pipe --headless --mute-audio --no-first-run "            \
  "--no-sandbox --disable-dev-shm-usage --disable-background-networking "      \
  "--enable-unsafe-webgpu --enable-unsafe-swiftshader "                        \
  "--autoplay-policy=no-user-gesture-required "                                \
  "--deterministic-mode --enable-begin-frame-control "                         \
  "--run-all-compositor-stages-before-draw "                                   \
  "--disable-new-content-rendering-timeout --disable-threaded-animation "      \
  "--disable-threaded-scrolling "                                              \
  "--disable-checker-imaging --disable-image-animation-resync "                \
  "--enable-surface-synchronization "                                          \
  "--disable-background-timer-throttling --disable-renderer-backgrounding "    \
  "--disable-background-media-suspend --video-threads=1"

Pipe *am_pipe_open(const char *path, size_t n) {
  if (!n || n > 32767 || memchr(path, 0, n))
    return NULL;
  Pipe *p = calloc(1, sizeof *p);
  if (!p)
    return NULL;
#ifdef _WIN32
  SECURITY_ATTRIBUTES sa = {sizeof sa, NULL, TRUE};
  HANDLE input = NULL, output = NULL;
  STARTUPINFOEXW startup = {0};
  startup.StartupInfo.cb = sizeof startup;
  PROCESS_INFORMATION pi;
  SIZE_T bytes = 0;
  wchar_t app[32768], cmd[32768];
  int len = MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, path, (int)n,
                                app, 32767);
  if (!len || len + sizeof(FLAGS) + 4 > 32767)
    goto fail;
  app[len] = 0;
  swprintf(cmd, 32768,
           L"\"%ls\" "
           L"" FLAGS,
           app);
  if (!CreatePipe(&input, &p->in, &sa, 65536) ||
      !CreatePipe(&p->out, &output, &sa, 65536) ||
      !SetHandleInformation(p->in, HANDLE_FLAG_INHERIT, 0) ||
      !SetHandleInformation(p->out, HANDLE_FLAG_INHERIT, 0))
    goto fail;
  // The Windows CRT reads the inherited descriptor table from lpReserved2.
  HANDLE handles[] = {input, output};
  unsigned char table[4 + 5 + 5 * sizeof(HANDLE)] = {5, 0, 0, 0, 0, 0, 0, 9, 9};
  memcpy(table + 9 + 3 * sizeof(HANDLE), handles, sizeof handles);
  startup.StartupInfo.lpReserved2 = table;
  startup.StartupInfo.cbReserved2 = sizeof table;
  InitializeProcThreadAttributeList(NULL, 1, 0, &bytes);
  startup.lpAttributeList = malloc(bytes);
  if (!startup.lpAttributeList || !InitializeProcThreadAttributeList(
                                      startup.lpAttributeList, 1, 0, &bytes)) {
    free(startup.lpAttributeList);
    goto fail;
  }
  BOOL ok = UpdateProcThreadAttribute(startup.lpAttributeList, 0,
                                      PROC_THREAD_ATTRIBUTE_HANDLE_LIST,
                                      handles, sizeof handles, NULL, NULL) &&
            CreateProcessW(app, cmd, NULL, NULL, TRUE,
                           CREATE_NO_WINDOW | EXTENDED_STARTUPINFO_PRESENT,
                           NULL, NULL, &startup.StartupInfo, &pi);
  DeleteProcThreadAttributeList(startup.lpAttributeList);
  free(startup.lpAttributeList);
  if (!ok)
    goto fail;
  CloseHandle(pi.hThread);
  p->process = pi.hProcess;
  CloseHandle(input);
  CloseHandle(output);
  return p;
fail:
  if (input)
    CloseHandle(input);
  if (output)
    CloseHandle(output);
  if (p->in)
    CloseHandle(p->in);
  if (p->out)
    CloseHandle(p->out);
#else
  char *app = strndup(path, n), flags[] = FLAGS, *args[64] = {app},
       *save = NULL;
  int pair[2];
  if (app && !socketpair(AF_UNIX, SOCK_STREAM | SOCK_CLOEXEC, 0, pair)) {
    int i = 1;
    for (char *s = strtok_r(flags, " ", &save); s;
         s = strtok_r(NULL, " ", &save))
      args[i++] = s;
    posix_spawn_file_actions_t a;
    if (!posix_spawn_file_actions_init(&a)) {
      if (!posix_spawn_file_actions_adddup2(&a, pair[1], 3) &&
          !posix_spawn_file_actions_adddup2(&a, pair[1], 4) &&
          !posix_spawn_file_actions_addclosefrom_np(&a, 5) &&
          !posix_spawn_file_actions_addopen(&a, 0, "/dev/null", O_RDONLY, 0) &&
          !posix_spawn_file_actions_addopen(&a, 1, "/dev/null", O_WRONLY, 0) &&
          !posix_spawn(&p->process, app, &a, NULL, args, environ)) {
        posix_spawn_file_actions_destroy(&a);
        close(pair[1]);
        free(app);
        p->in = p->out = pair[0];
        struct timeval timeout = {60, 0};
        setsockopt(p->in, SOL_SOCKET, SO_SNDTIMEO, &timeout, sizeof timeout);
        return p;
      }
      posix_spawn_file_actions_destroy(&a);
    }
    close(pair[0]);
    close(pair[1]);
  }
  free(app);
#endif
  free(p);
  return NULL;
}

int32_t am_pipe_write(Pipe *p, const char *data, size_t size) {
  while (size) {
#ifdef _WIN32
    DWORD sent;
    if (!WriteFile(p->in, data, (DWORD)size, &sent, NULL) || !sent)
      return 0;
#else
    ssize_t sent = send(p->in, data, size, MSG_NOSIGNAL);
    if (sent < 0 && errno == EINTR)
      continue;
    if (sent <= 0)
      return 0;
#endif
    data += sent;
    size -= sent;
  }
  return 1;
}

uint64_t am_pipe_read(Pipe *p, char *data, size_t size, uint32_t wait_ms) {
#ifdef _WIN32
  DWORD available, got;
  ULONGLONG end = GetTickCount64() + wait_ms;
  while (PeekNamedPipe(p->out, NULL, 0, NULL, &available, NULL)) {
    if (available)
      return ReadFile(p->out, data, (DWORD)size, &got, NULL) ? got : 0;
    if (GetTickCount64() >= end)
      break;
    Sleep(1);
  }
#else
  struct pollfd fd = {p->out, POLLIN, 0};
  while (1) {
    int rc = poll(&fd, 1, wait_ms);
    if (rc < 0 && errno == EINTR)
      continue;
    if (rc <= 0)
      break;
    ssize_t n = read(p->out, data, size);
    if (n < 0 && errno == EINTR)
      continue;
    if (n > 0)
      return n;
    break;
  }
#endif
  return 0;
}

void am_pipe_close(Pipe *p) {
#ifdef _WIN32
  CloseHandle(p->in);
  CloseHandle(p->out);
  if (WaitForSingleObject(p->process, 1500) == WAIT_TIMEOUT)
    TerminateProcess(p->process, 1);
  CloseHandle(p->process);
#else
  close(p->in);
  for (int i = 0; i < 150; i++) {
    pid_t pid = waitpid(p->process, NULL, WNOHANG);
    if (pid == p->process || (pid < 0 && errno == ECHILD))
      goto done;
    usleep(10000);
  }
  kill(p->process, SIGKILL);
  while (waitpid(p->process, NULL, 0) < 0 && errno == EINTR) {
  }
done:
#endif
  free(p);
}
