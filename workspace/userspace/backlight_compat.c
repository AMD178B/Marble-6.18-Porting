// SPDX-License-Identifier: MIT
/* Private display-process adapter. Does not change libc, SELinux or driver state.
 * Only use with audited libsdmcore SHA58850fb4... and libsdmutils Sys::open_. */
typedef int (*open_fn)(const char *, int, ...);
extern int *__errno(void);
extern open_fn sdm_open __asm__("_ZN3sdm3Sys5open_E");
static open_fn original_open;
#define ENOENT 2
#define O_CREAT 0100
#define O_TMPFILE 020200000
static int equal(const char *a, const char *b) {
  if (!a || !b) return 0;
  while (*a && *a == *b) { ++a; ++b; }
  return *a == *b;
}
static const char *fallback_path(const char *p) {
  if (equal(p, "/sys/class/mi_display/disp-DSI-0/brightness_clone"))
    return "/sys/class/backlight/panel0-backlight/brightness";
  if (equal(p, "/sys/class/mi_display/disp-DSI-0/max_brightness_clone"))
    return "/sys/class/backlight/panel0-backlight/max_brightness";
  return (const char *)0;
}
__attribute__((visibility("default")))
int marble_sdm_open_compat(const char *path, int flags, ...) {
  unsigned mode = 0;
  if ((flags & O_CREAT) || ((flags & O_TMPFILE) == O_TMPFILE)) {
    __builtin_va_list ap;
    __builtin_va_start(ap, flags);
    mode = __builtin_va_arg(ap, unsigned);
    __builtin_va_end(ap);
  }
  int fd = original_open(path, flags, mode);
  if (fd >= 0 || *__errno() != ENOENT) return fd;
  const char *fallback = fallback_path(path);
  if (!fallback) return fd;
  /* Original errno remains meaningful when no fallback is attempted;
   * fallback failures return their own errno. Never turn an error into success. */
  return original_open(fallback, flags, mode);
}
__attribute__((constructor)) static void install_private_adapter(void) {
  /* NODELETE pins this code while Sys::open_ may refer to it.
   * Repeated initialization must never capture our own wrapper. */
  if (original_open || sdm_open == marble_sdm_open_compat) return;
  original_open = sdm_open;
  if (original_open && original_open != marble_sdm_open_compat)
    sdm_open = marble_sdm_open_compat;
}
