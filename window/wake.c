#include <stdint.h>
// Wakes the window from another thread. The window's own service can't leave its thread.
extern uint64_t blood_ui_post_event(uint64_t, uint64_t, uint64_t, int64_t, int64_t);
void window_wake(uint64_t host) { if (host) blood_ui_post_event(host, 200, 0, 0, 0); }

#ifdef _WIN32
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdlib.h>
#include <wchar.h>
// Runs the command beside the window with everything this program was given: its words, its pipes and its folder.
int32_t window_hand(const uint8_t *path, size_t n) {
    static wchar_t program[32768], line[33000];
    if (!n || !MultiByteToWideChar(CP_UTF8, 0, (const char *)path, (int)n, program, 32768)) return 1;
    const wchar_t *p = GetCommandLineW();
    for (int quoted = 0; *p && (quoted || (*p != L' ' && *p != L'\t')); p++) if (*p == L'"') quoted = !quoted;
    _snwprintf(line, 32999, L"\"%ls\"%ls", program, p);
    STARTUPINFOW si = { sizeof si };
    PROCESS_INFORMATION pi;
    si.dwFlags = STARTF_USESTDHANDLES;
    si.hStdInput = GetStdHandle(STD_INPUT_HANDLE);
    si.hStdOutput = GetStdHandle(STD_OUTPUT_HANDLE);
    si.hStdError = GetStdHandle(STD_ERROR_HANDLE);
    if (!CreateProcessW(program, line, NULL, NULL, TRUE, CREATE_NO_WINDOW, NULL, NULL, &si, &pi)) return 1;
    CloseHandle(pi.hThread);
    WaitForSingleObject(pi.hProcess, INFINITE);
    DWORD code = 1;
    GetExitCodeProcess(pi.hProcess, &code);
    CloseHandle(pi.hProcess);
    return (int32_t)code;
}
#else
#include <stddef.h>
int32_t window_hand(const uint8_t *path, size_t n) { (void)path; (void)n; return 1; }
#endif
