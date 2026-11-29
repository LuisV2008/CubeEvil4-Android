// "First person" (1.1.8, app menu, off by default): the shoulder camera (CameraQuasiFPS::move) sits near Leon's eyes and
// keeps its own viewing direction, so aiming with the stick still works. The switch is bit 31 of the aim bits; the eye
// height, the forward offset and the hide step come through re4_core_set_first_person_view (b = forward + 1000 * hide).
#include "types.h"
#include "vec.h"
#include "global.h"
#include "player.h"
#include "pl_body.h"

#include <atomic>
#include <math.h>

extern "C" void re4_log(const char* fmt, ...);
extern cPlayer* pPL;

namespace {
std::atomic<int> gOn(0);
std::atomic<int> gHeight(1700);  // game units above Leon's position
std::atomic<int> gForward(250);  // game units ahead of Leon along the horizontal viewing direction
std::atomic<int> gHide(0);       // 0 off; 1 or more: Leon's head, hair and eyes are not drawn
u32 gCameraFrame = 0;            // pG->Frame_cnt of the last first-person camera frame
bool gCameraSeen = false;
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
    gCameraFrame = pG->Frame_cnt;
    gCameraSeen = true;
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

// trans.cpp, while a model is drawn: 1 for Leon's own head, hair and eye models while the first-person camera runs.
// Only those three models: the body, the hands and the weapon are drawn as always. In cutscenes and other cameras
// re4_first_person is not called, so the head comes back by itself.
int re4_first_person_hidden(const void* info)
{
    if (!gOn.load(std::memory_order_relaxed) || gHide.load(std::memory_order_relaxed) <= 0 || !gCameraSeen ||
        pG->Frame_cnt - gCameraFrame > 2 || !pPL || !pPL->Body) {
        return 0;
    }
    const cPlBody* body = pPL->Body;
    return info && (info == body->m_pFace || info == body->m_pHead || info == body->m_pHair);
}

}  // extern "C"
