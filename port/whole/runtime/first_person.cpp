// "First person" (1.1.8, app menu, off by default): the shoulder camera (CameraQuasiFPS::move) sits near Leon's eyes and
// keeps its own viewing direction, so aiming with the stick still works. The switch is bit 31 of the aim bits; the eye
// height, the forward offset and the hide step come through re4_core_set_first_person_view (b = forward + 1000 * hide).
#include "types.h"
#include "vec.h"
#include "global.h"
#include "player.h"

#include <atomic>
#include <math.h>

extern "C" void re4_log(const char* fmt, ...);
extern cPlayer* pPL;

namespace {
std::atomic<int> gOn(0);
std::atomic<int> gHeight(1700);  // game units above Leon's position
std::atomic<int> gForward(250);  // game units ahead of Leon along the horizontal viewing direction
std::atomic<int> gHide(0);       // 0 off; 1..4: parts above 1900 - 150 * step units over the feet are hidden
int gHideLogged = -1;
}  // namespace

extern "C" {

void re4_first_person_set(int on)
{
    const int want = on ? 1 : 0;
    if (gOn.exchange(want) != want) {
        re4_log("first person: %s", want ? "on" : "off (as the game)");
    }
}

void re4_core_set_first_person_view(int height, int packed)
{
    gHeight.store(height);
    gForward.store(packed % 1000);
    gHide.store(packed / 1000);
    re4_log("first person: eye height %d, forward %d, hide %d", height, packed % 1000, packed / 1000);
}

void re4_first_person(Vec* campos, Vec* target, f32* walkRatio)
{
    static bool changed = false;
    static f32 saved = 0.0f;
    if (!gOn.load(std::memory_order_relaxed) || !pPL) {
        if (changed) {
            *walkRatio = saved;  // the game's own smoothing comes back
            changed = false;
        }
        return;
    }
    if (!changed) {
        saved = *walkRatio;
        changed = true;
    }
    *walkRatio = 0.0f;  // no camera lag while Leon moves
    const float dx = target->x - campos->x;
    const float dy = target->y - campos->y;
    const float dz = target->z - campos->z;
    const float flat = sqrtf(dx * dx + dz * dz);
    float fx = 0.0f;
    float fz = 0.0f;
    if (flat > 1.0f) {
        fx = dx / flat;
        fz = dz / flat;
    }
    const float ahead = (float) gForward.load(std::memory_order_relaxed);
    campos->x = pPL->pos.x + fx * ahead;
    campos->y = pPL->pos.y + (float) gHeight.load(std::memory_order_relaxed);
    campos->z = pPL->pos.z + fz * ahead;
    target->x = campos->x + dx;
    target->y = campos->y + dy;
    target->z = campos->z + dz;
}

// player.cpp / pl_class.cpp, after the game placed the parts: the parts high above the feet are collapsed to a point.
void re4_first_person_hide(cPlayer* pl)
{
    const int step = gHide.load(std::memory_order_relaxed);
    if (!gOn.load(std::memory_order_relaxed) || step <= 0 || !pl) {
        return;
    }
    const float cut = 1900.0f - 150.0f * (float) step;
    const int n = pl->nParts;
    const int logIt = step != gHideLogged;
    gHideLogged = step;
    for (int i = 0; i < n; i++) {
        cParts* p = pl->getPartsPtr(i);
        if (!p) {
            continue;
        }
        const float rel = p->world.y - pl->pos.y;
        if (logIt) {
            re4_log("first person: part %d at height %.0f%s", i, rel, rel > cut ? " (hidden)" : "");
        }
        if (rel > cut) {
            for (int r = 0; r < 3; r++) {
                for (int c = 0; c < 3; c++) {
                    p->mat[r][c] = 0.0f;
                }
            }
        }
    }
}

}  // extern "C"
