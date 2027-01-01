// Chromium reserves descriptors 3 and 4 for DevTools. Process.spawn_io
// exposes only the three standard streams. Keep all protocol logic in Blood.
#define _GNU_SOURCE
#include <stdatomic.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#ifdef _WIN32
#include <windows.h>
#include <wchar.h>
#include <bcrypt.h>
typedef struct Pipe {
  HANDLE process, in, out, ready;
  struct Pipe *next;
} Pipe;
#else
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <signal.h>
#include <spawn.h>
#ifdef __APPLE__
#include <pthread.h>
#include <sys/event.h>
#else
#include <sys/prctl.h>
#endif
#include <sys/socket.h>
#include <sys/statvfs.h>
#include <sys/wait.h>
#include <unistd.h>
extern char **environ;
typedef struct Pipe {
  pid_t process;
  int in, out;
  struct Pipe *next;
} Pipe;
#endif

// On a Mac Chromium draws by its own clock: it has no frames one asks for.
#ifdef __APPLE__
#define BY_FRAME
#else
#define BY_FRAME                                                               \
  "--deterministic-mode --enable-begin-frame-control "                         \
  "--run-all-compositor-stages-before-draw "
#endif
#define FLAGS                                                                  \
  "--remote-debugging-pipe --headless --mute-audio --no-first-run "            \
  "--no-sandbox --disable-dev-shm-usage --disable-background-networking "      \
  "--enable-unsafe-webgpu --enable-unsafe-swiftshader "                        \
  "--autoplay-policy=no-user-gesture-required "                                \
  BY_FRAME                                                                     \
  "--disable-new-content-rendering-timeout --disable-threaded-animation "      \
  "--disable-threaded-scrolling "                                              \
  "--disable-checker-imaging --disable-image-animation-resync "                \
  "--enable-surface-synchronization "                                          \
  "--disable-background-timer-throttling --disable-renderer-backgrounding "    \
  "--disable-background-media-suspend --video-threads=1"

uint64_t am_pipe_memory_gib(void) {
#ifdef _WIN32
  MEMORYSTATUSEX m = {sizeof m};
  if (GlobalMemoryStatusEx(&m))
    return m.ullTotalPhys >> 30;
#else
  long pages = sysconf(_SC_PHYS_PAGES), bytes = sysconf(_SC_PAGESIZE);
  if (pages > 0 && bytes > 0)
    return ((uint64_t)pages * bytes) >> 30;
#endif
  return 1;
}

#ifdef _WIN32
// CreatePipe cannot wait for a reply with a deadline. Use an overlapped
// read handle so every protocol round trip avoids a Windows timer tick.
static int response_pipe(Pipe *p, HANDLE *output, SECURITY_ATTRIBUTES *sa) {
  wchar_t name[96];
  unsigned long long nonce[2];
  if (BCryptGenRandom(NULL, (PUCHAR)nonce, sizeof nonce,
                     BCRYPT_USE_SYSTEM_PREFERRED_RNG) != 0)
    return 0;
  swprintf(name, 96, L"\\\\.\\pipe\\automedia-%016llx%016llx",
           nonce[0], nonce[1]);
  p->ready = CreateEventW(NULL, TRUE, FALSE, NULL);
  if (!p->ready)
    return 0;
  p->out = CreateNamedPipeW(name, PIPE_ACCESS_INBOUND | FILE_FLAG_OVERLAPPED |
                            FILE_FLAG_FIRST_PIPE_INSTANCE,
                            PIPE_TYPE_BYTE | PIPE_READMODE_BYTE | PIPE_WAIT |
                            PIPE_REJECT_REMOTE_CLIENTS, 1, 0, 65536, 0, NULL);
  if (p->out == INVALID_HANDLE_VALUE) {
    p->out = NULL;
    return 0;
  }
  *output = CreateFileW(name, GENERIC_WRITE, 0, sa, OPEN_EXISTING, 0, NULL);
  if (*output == INVALID_HANDLE_VALUE) {
    *output = NULL;
    return 0;
  }
  return 1;
}
#endif

// A worker ends with the engine that started it. On Windows the engine's job
// object sees to that.
#ifdef __APPLE__
static void *ends_with_it(void *queue) {
  struct kevent gone;
  while (kevent((int)(intptr_t)queue, NULL, 0, &gone, 1, NULL) < 0 &&
         errno == EINTR) {
  }
  kill(getpid(), SIGKILL);
  return NULL;
}
#endif
int32_t am_pipe_bound(uint64_t engine) {
#ifdef __APPLE__
  if (!engine)
    return 1;
  struct kevent watch;
  pthread_t thread;
  int queue = kqueue();
  EV_SET(&watch, engine, EVFILT_PROC, EV_ADD, NOTE_EXIT, 0, NULL);
  // Registered first, then asked: it can't end unseen in between.
  return queue >= 0 && !kevent(queue, &watch, 1, NULL, 0, NULL) &&
         (uint64_t)getppid() == engine &&
         !pthread_create(&thread, NULL, ends_with_it, (void *)(intptr_t)queue) &&
         !pthread_detach(thread);
#elif !defined(_WIN32)
  prctl(PR_SET_PDEATHSIG, SIGKILL);
  return !engine || (uint64_t)getppid() == engine;
#else
  (void)engine;
  return 1;
#endif
}

uint64_t am_pipe_free(const char *path, size_t n) {
  char name[4096];
  if (n >= sizeof name)
    return 0;
  memcpy(name, path, n);
  name[n] = 0;
#ifdef _WIN32
  wchar_t wide[4096];
  ULARGE_INTEGER left;
  if (MultiByteToWideChar(CP_UTF8, 0, name, -1, wide, 4096) &&
      GetDiskFreeSpaceExW(wide, &left, NULL, NULL))
    return left.QuadPart;
#else
  struct statvfs s;
  if (!statvfs(name, &s))
    return (uint64_t)s.f_bavail * s.f_frsize;
#endif
  return 0;
}

// Every browser that runs, so that a program that closes needn't wait for one
// that is busy or silent.
static Pipe *live;
static atomic_flag busy = ATOMIC_FLAG_INIT;
static int stopped;
static void lock(void) {
  while (atomic_flag_test_and_set(&busy)) {
  }
}
static void unlock(void) { atomic_flag_clear(&busy); }
static Pipe *opened(Pipe *p);

static void end(Pipe *p) {
#ifdef _WIN32
  TerminateProcess(p->process, 1);
#else
  kill(p->process, SIGKILL);
#endif
}

// Ends them all at once, and lets no more begin. Whoever reads from one is
// told that it closed, and still has to close its handle.
void am_pipe_stop(void) {
  lock();
  stopped = 1;
  for (Pipe *p = live; p; p = p->next)
    end(p);
  unlock();
}

// Ends one of them from another thread, if it is still there.
void am_pipe_leave(Pipe *one) {
  lock();
  for (Pipe *p = live; p; p = p->next)
    if (p == one)
      end(p);
  unlock();
}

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
      !response_pipe(p, &output, &sa) ||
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
  return opened(p);
fail:
  if (input)
    CloseHandle(input);
  if (output)
    CloseHandle(output);
  if (p->in)
    CloseHandle(p->in);
  if (p->out)
    CloseHandle(p->out);
  if (p->ready)
    CloseHandle(p->ready);
#else
  char *app = strndup(path, n), flags[] = FLAGS, *args[64] = {app},
       *save = NULL;
  int pair[2];
#ifdef __APPLE__
  // What the browser isn't given by name is closed there.
  if (app && !socketpair(AF_UNIX, SOCK_STREAM, 0, pair)) {
    fcntl(pair[0], F_SETFD, FD_CLOEXEC);
    fcntl(pair[1], F_SETFD, FD_CLOEXEC);
#else
  if (app && !socketpair(AF_UNIX, SOCK_STREAM | SOCK_CLOEXEC, 0, pair)) {
#endif
    int i = 1;
    for (char *s = strtok_r(flags, " ", &save); s;
         s = strtok_r(NULL, " ", &save))
      args[i++] = s;
    posix_spawn_file_actions_t a;
    posix_spawnattr_t *how = NULL;
#ifdef __APPLE__
    posix_spawnattr_t only;
    if (!posix_spawnattr_init(&only) &&
        !posix_spawnattr_setflags(&only, POSIX_SPAWN_CLOEXEC_DEFAULT))
      how = &only;
#endif
    if (!posix_spawn_file_actions_init(&a)) {
      if (!posix_spawn_file_actions_adddup2(&a, pair[1], 3) &&
          !posix_spawn_file_actions_adddup2(&a, pair[1], 4) &&
#ifndef __APPLE__
          !posix_spawn_file_actions_addclosefrom_np(&a, 5) &&
#endif
          !posix_spawn_file_actions_addopen(&a, 0, "/dev/null", O_RDONLY, 0) &&
          !posix_spawn_file_actions_addopen(&a, 1, "/dev/null", O_WRONLY, 0) &&
          // What Chromium says about itself is noise, unless someone asks.
          (getenv("AUTOMEDIA_BROWSER_LOG") ||
           !posix_spawn_file_actions_addopen(&a, 2, "/dev/null", O_WRONLY,
                                             0)) &&
          !posix_spawn(&p->process, app, &a, how, args, environ)) {
        posix_spawn_file_actions_destroy(&a);
        close(pair[1]);
        free(app);
        p->in = p->out = pair[0];
        struct timeval timeout = {60, 0};
        setsockopt(p->in, SOL_SOCKET, SO_SNDTIMEO, &timeout, sizeof timeout);
#ifdef __APPLE__
        int on = 1;
        setsockopt(p->in, SOL_SOCKET, SO_NOSIGPIPE, &on, sizeof on);
#endif
        return opened(p);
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

static Pipe *opened(Pipe *p) {
  lock();
  p->next = live;
  live = p;
  if (stopped)
    end(p);
  unlock();
  return p;
}

int32_t am_pipe_write(Pipe *p, const char *data, size_t size) {
  while (size) {
#ifdef _WIN32
    DWORD sent;
    if (!WriteFile(p->in, data, (DWORD)size, &sent, NULL) || !sent)
      return 0;
#else
#ifdef __APPLE__
    ssize_t sent = send(p->in, data, size, 0);
#else
    ssize_t sent = send(p->in, data, size, MSG_NOSIGNAL);
#endif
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

// A deadline is distinct from EOF. Reads are at most 64 KiB, so the
// sentinel cannot collide with a byte count.
uint64_t am_pipe_read(Pipe *p, char *data, size_t size, uint32_t wait_ms) {
#ifdef _WIN32
  DWORD got = 0;
  OVERLAPPED read = {0};
  read.hEvent = p->ready;
  if (ReadFile(p->out, data, (DWORD)size, &got, &read))
    return got;
  if (GetLastError() != ERROR_IO_PENDING)
    return 0;
  DWORD wait = WaitForSingleObject(p->ready, wait_ms);
  if (wait != WAIT_OBJECT_0) {
    CancelIoEx(p->out, &read);
    if (GetOverlappedResult(p->out, &read, &got, TRUE))
      return got;
    return wait == WAIT_TIMEOUT && GetLastError() == ERROR_OPERATION_ABORTED
               ? UINT64_MAX : 0;
  }
  return GetOverlappedResult(p->out, &read, &got, FALSE) ? got : 0;
#else
  struct pollfd fd = {p->out, POLLIN, 0};
  while (1) {
    int rc = poll(&fd, 1, wait_ms);
    if (rc < 0 && errno == EINTR)
      continue;
    if (!rc)
      return UINT64_MAX;
    if (rc < 0)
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
  lock();
  for (Pipe **at = &live; *at; at = &(*at)->next)
    if (*at == p) {
      *at = p->next;
      break;
    }
  unlock();
#ifdef _WIN32
  CloseHandle(p->in);
  CloseHandle(p->out);
  CloseHandle(p->ready);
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
