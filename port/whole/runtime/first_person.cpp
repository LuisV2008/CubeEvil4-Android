// "First person" (1.1.8, app menu, off by default): the shoulder camera (CameraQuasiFPS::move) sits near Leon's eyes and
// keeps its own viewing direction, so aiming with the stick still works. The switch is bit 31 of the aim bits; the eye
// height and how far ahead of Leon the camera sits come through re4_core_set_first_person_view.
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
}  // namespace

extern "C" {

void re4_first_person_set(int on)
{
    const int want = on ? 1 : 0;
    if (gOn.exchange(want) != want) {
        re4_log("first person: %s", want ? "on" : "off (as the game)");
    }
}

// The app (through the aim loop of core_mode.cpp): eye height and forward offset, any thread.
void re4_core_set_first_person_view(int height, int forward)
{
    gHeight.store(height);
    gForward.store(forward);
    re4_log("first person: eye height %d, forward %d", height, forward);
}

// cam_qfps.cpp: camera position and target in world space, after the game computed them.
void re4_first_person(Vec* campos, Vec* target)
{
    if (!gOn.load(std::memory_order_relaxed) || !pPL) {
        return;
    }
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

}  // extern "C"
