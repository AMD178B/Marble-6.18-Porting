// SPDX-License-Identifier: GPL-2.0-only
/* Host check of the actual transaction helpers and MI userspace event ABI.
 * The fake handles below only carry identity. No hardware completion is inferred.
 */
#include <assert.h>
#include <errno.h>
#include <stdbool.h>
#include <stdio.h>
#include "sde/sde_cwb_transaction.h"
#include "dsi/dsi_display_legacy_als_abi.h"

struct drm_framebuffer { unsigned int width, height; };
struct msm_gem_address_space { int domain; };
struct dma_fence { int id; };

static void test_writeback(void)
{
	struct cwb_channel ch = { 0 };
	struct drm_framebuffer fb = { 96, 96 };
	struct msm_gem_address_space space = { 1 };
	struct dma_fence fence = { 1 };
	struct cwb_transaction tx = { .fb = &fb, .aspace = &space };
	struct cwb_transaction other;

	assert(cwb_admit(&ch, NULL) == CWB_NO_TARGET);
	assert(cwb_admit(&ch, &tx) == CWB_NO_TARGET);
	tx.fence = &fence;
	other = tx;
	assert(cwb_admit(&ch, &tx) == CWB_PROGRAM);
	assert(cwb_admit(&ch, &other) == CWB_REJECT_UNSTARTED);
	assert(!cwb_arm(&ch, tx.seq + 1));
	assert(cwb_arm(&ch, tx.seq));
	assert(!cwb_retire_drained(&ch, tx.seq));
	cwb_done_irq(&ch);
	assert(ch.phase == CWB_DONE_AWAITING_ACK);
	assert(!cwb_retire_drained(&ch, tx.seq + 1));
	assert(cwb_retire_drained(&ch, tx.seq) == &tx);
	assert(!cwb_retire_drained(&ch, tx.seq));

	assert(cwb_admit(&ch, &other) == CWB_PROGRAM);
	assert(cwb_arm(&ch, other.seq));
	ch.phase = CWB_WB2_WAITING_STOP;
	cwb_timeout(&ch, tx.seq);
	assert(ch.phase == CWB_WB2_WAITING_STOP);
	cwb_timeout(&ch, other.seq);
	cwb_done_irq(&ch);
	assert(ch.phase == CWB_QUARANTINED && other.status == -ETIMEDOUT);
	assert(cwb_admit(&ch, &tx) == CWB_REJECT_UNSTARTED);
	assert(cwb_retire_drained(&ch, other.seq) == &other);
	ch.suspending = true;
	assert(cwb_admit(&ch, &tx) == CWB_REJECT_UNSTARTED);
	ch.suspending = false;
	ch.last_seq = ~0ULL;
	assert(cwb_admit(&ch, &tx) == CWB_REJECT_UNSTARTED);
	puts("PASS CWB admission, sequence, IRQ, drain, WB2 stop timeout, quarantine and suspend");
}

static void test_als(void)
{
	_Static_assert(sizeof(struct legacy_als_request) == 12, "MI request");
	_Static_assert(sizeof(struct legacy_als_event) == 16, "MI event");
	_Static_assert(LEGACY_ALS_REGISTER == 0x400c4407, "MI register");
	_Static_assert(LEGACY_ALS_DEREGISTER == 0x400c4408, "MI deregister");
	for (unsigned int i = 0; i <= LEGACY_ALS_EVENT_COUNT; ++i)
		assert(legacy_als_supported(i) == (i == 0 || i == 4 || i == 5 || i == 6));

	const unsigned int values[] = { 20, 245, 30, 120 };

	for (unsigned int i = 0; i < 4; ++i) {
		unsigned int type = i < 2 ? LEGACY_ALS_DBV : LEGACY_ALS_FPS;
		struct legacy_als_event ev = legacy_als_event(type, values[i]);

		assert(ev.display == 0 && ev.type == type);
		assert(ev.length == sizeof(ev) && ev.value == values[i]);
	}
	puts("PASS MI event sizes, ioctl numbers, event filter, DBV and FPS payloads");
}

int main(void)
{
	test_writeback();
	test_als();
	return 0;
}
