// SPDX-License-Identifier: MIT
/* Exercise the service shim with synthetic fds, never a live touch device. */
#include <assert.h>
#include <errno.h>
#include <stdio.h>
#include <string.h>
#include <linux/xiaomi_touch.h>

int test_errno;
static unsigned int seen, calls;
static int mode, value, result;

long test_readlink(const char *path, char *buf, unsigned long size)
{
	const char *name = !strcmp(path, "/proc/self/fd/17") ?
		"/dev/xiaomi-touch" : "/dev/unrelated";
	size_t len = strlen(name);

	assert(size >= len);
	memcpy(buf, name, len);
	return len;
}

int test_forward(int fd, unsigned int cmd, void *arg)
{
	int *request = arg;

	calls++;
	seen = cmd;
	if (fd != 17)
		return 11;
	mode = request[0];
	value = request[1];
	if (cmd == TOUCH_IOC_GET_CUR_VALUE)
		request[1] = 1;
	return result;
}

int shim_ioctl(int fd, unsigned int cmd, void *arg);

int main(void)
{
	int req[] = { 0, 14, 1 };

	_Static_assert(sizeof(struct touch_mode_request) == 8, "TouchFeature layout");
	_Static_assert(TOUCH_IOC_SET_CUR_VALUE == 0x40085400U, "SET");
	_Static_assert(TOUCH_IOC_GET_CUR_VALUE == 0x80085401U, "GET");
	assert(shim_ioctl(17, 0x5400, req) == 0);
	assert(seen == TOUCH_IOC_SET_CUR_VALUE && mode == TOUCH_MODE_DOUBLETAP_GESTURE);
	assert(value == 1 && calls == 1);
	req[1] = 21;
	assert(shim_ioctl(17, 0x5401, req) == 0);
	assert(seen == TOUCH_IOC_GET_CUR_VALUE && mode == TOUCH_MODE_SINGLETAP_GESTURE);
	assert(req[0] == 1 && calls == 2);
	assert(shim_ioctl(17, 0x5400, req) == -1 && test_errno == EINVAL);
	req[0] = 0;
	req[2] = 2;
	assert(shim_ioctl(17, 0x5400, req) == -1 && test_errno == EINVAL);
	req[1] = 99;
	assert(shim_ioctl(17, 0x5400, req) == -1 && test_errno == EOPNOTSUPP);
	assert(shim_ioctl(17, 0x5402, req) == -1 && test_errno == EOPNOTSUPP);
	assert(shim_ioctl(17, 0x5401, NULL) == -1 && test_errno == EFAULT);
	assert(calls == 2);
	assert(shim_ioctl(18, 0x5400, req) == 11 && seen == 0x5400 && calls == 3);
	req[1] = 14;
	result = -1;
	assert(shim_ioctl(17, 0x5401, req) == -1 && req[0] == 0);
	assert(calls == 4);
	puts("PASS TouchFeature ioctl layout, gesture translation, error paths and fd scope");
	return 0;
}
