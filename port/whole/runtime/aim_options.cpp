// The app menu's aim settings for touch and controllers (wish of the project owner, 30.10.2026: the
// Controls page, "Invert vertical" and "Aim speed" beside each other, for aiming the knife and the guns
// with a stick, the touch controls' or a controller's, not with the gyro). Compiled with the game's
// flags into libre4_main; the app sends both at its start and at every change (re4_core_set_aim).
//
//  - "Invert vertical" is the game's own option (its Options, Controller: "reverse", CFG_AIM_REVERSE in
//    pSys->Config_flg; PlWepLockCtrl, the scope, the binoculars and the harpoon read it). The app's switch
//    sets it at the next game frame (the game thread, a frame hook) and again after the system file was
//    read (card.cpp through runtime/game_language.cpp re4_game_language_after_card): the app's choice wins
//    over the saved one, as the language does. A change in the game's own options holds until then.
//  - "Aim speed" scales the stick's turn while aiming (patch 0151: PlWepLockCtrl and CameraScope::move),
//    0.5 .. 3, 1 as the game.
//  - "Auto aim" (wish of the project owner, 30.10.2026) is the game's own lock-on, CFG_LOCK_ON in
//    pSys->Config_flg, until now only in the debug menu's config page (AUTO_LOCK_ON): at aim start the
//    gun turns to the best enemy in front (cPlWep::lockInit, SearchLockEm, PlSetLockPitch) and follows it
//    for 10 frames (lockMove, PlWepAutoTrack); set as "Invert vertical" is.
//  - "Always run" (wish of the project owner, 30.10.2026): Leon runs without the run key and walks while
//    it is held (patch 0156: the four run checks of player.cpp ask re4_run_held). Only there: the key
//    keeps its other uses (cancel, quick turn, menus).
//  - "Reload without aiming" (1.1.0, keyboard; the idea from a user's "ModernTPS" mod, our own code): the app asks for
//    one reload when the keyboard's reload key is pressed without the aim (re4_core_quick_reload); patch 0241 lets
//    cPlayer::keyReload answer yes once, within 15 game frames. The game itself then reloads through its own way
//    (actionSelect while standing or walking, setRno 6/4; without the aim key PlReloadDirect 1, the direct reload of
//    its control type 1), only when the weapon can reload (reloadable), never in a scene or another routine.
//  - "Vibration" (1.1.0, a user's report 19.11.2026: no rumble on a DualSense nor the phone): the game's own
//    switch (its Options, Controller: "vibration", CFG_VIBRATION in pSys->Config_flg) follows the app's menu:
//    on unless the app's "Vibration" is Off. The game's switch was off in most testers' system files (the
//    prototype's new system file has it off, and its Options apply a change only with A), so the game never
//    started the motor and the app had nothing to pass on. Set as "Invert vertical" is.
#include "types.h"
#include "global.h"
#include "main.h"
#include "item.h"

#include <atomic>
#include <cstdlib>
#include <string.h>
#include <time.h>

extern "C" void re4_log(const char* fmt, ...);
extern "C" void re4_add_frame_hook(void (*hook)(unsigned));  // runtime/pad.cpp
extern "C" void re4_health_bars_set(int on);                 // runtime/health_bars.cpp (1.1.0)
extern "C" void re4_stack_items_set(int step);               // runtime/cheats.cpp (1.1.0, patch 0254)
extern "C" void re4_bloody_set(int on);                      // runtime/bloody.cpp (1.1.3, patch 0258)
extern "C" void re4_rapid_fire_set(int on);                  // runtime/rapid_fire.cpp (1.1.6, patch 0263)
extern "C" void re4_rapid_knife_set(int on);                 // runtime/rapid_fire.cpp (1.1.8, patch 0265)
extern "C" void re4_parry_set(int on);                       // runtime/parry.cpp (1.1.8, patch 0264)
extern "C" void re4_first_person_set(int on);                // runtime/first_person.cpp
extern "C" void re4_merchant_all_set(int bits);              // runtime/cheats.cpp (1.1.3, patch 0259)

namespace {

std::atomic<int> gInvert(-1);       // the app's "Invert vertical", -1 before it sent anything
std::atomic<int> gLock(-1);         // the app's "Auto aim", -1 before it sent anything
std::atomic<int> gVib(-1);          // the app's "Vibration" not Off, -1 before it sent anything (bits 4/5)
std::atomic<bool> gRun(false);      // the app's "Always run"
std::atomic<bool> gFar(false);      // the app's "Far camera" (patch 0171)
std::atomic<int> gFov(0);           // the app's "Field of view" in degrees, -15 .. 15 (patch 0205)

// The field of view from the aim bits: bits 24..29 hold degrees + 32 (0: an app without it, as the game).
int fovOf(int bits)
{
    const int field = (bits >> 24) & 63;
    if (field == 0) {
        return 0;
    }
    const int fov = field - 32;
    return fov < -15 ? -15 : fov > 15 ? 15 : fov;
}
std::atomic<int> gSpeed(100);       // the app's "Aim speed" in percent
std::atomic<bool> gPending(false);  // the game's option to be set at the next game frame
std::atomic<bool> gHooked(false);
std::atomic<int> gFromGame(-1);     // the game's own options changed "reverse" (patch 0188): 0 / 1 for the app
std::atomic<long> gReloadAt{-1};    // when the app asked for a reload (re4_core_quick_reload), ms; -1 none waiting
unsigned gReloadLines;

long nowMs()
{
    timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (long) t.tv_sec * 1000 + t.tv_nsec / 1000000;
}
std::atomic<int> gVibFromGame(-1);  // the game's own options changed "vibration" (1.1.0): 0 / 1 for the app

void applyLock(const char* why)
{
    const int lock = gLock.load();
    if (lock < 0 || !pSys) {
        return;
    }
    if ((CfgFlagChk(pSys, CFG_LOCK_ON) != 0) == (lock != 0)) {
        return;
    }
    if (lock) {
        CfgFlagOn(pSys, CFG_LOCK_ON);
    } else {
        CfgFlagOff(pSys, CFG_LOCK_ON);
    }
    re4_log("aim: auto aim (the game's lock-on) %s (%s)", lock ? "on" : "off", why);
}

void applyVibration(const char* why)
{
    const int vib = gVib.load();
    if (vib < 0 || !pSys) {
        return;
    }
    if ((CfgFlagChk(pSys, CFG_VIBRATION) != 0) == (vib != 0)) {
        return;
    }
    if (vib) {
        CfgFlagOn(pSys, CFG_VIBRATION);
    } else {
        CfgFlagOff(pSys, CFG_VIBRATION);
    }
    re4_log("pad: the game's vibration %s (%s)", vib ? "on" : "off", why);
}

void apply(const char* why)
{
    applyLock(why);
    applyVibration(why);
    const int invert = gInvert.load();
    if (invert < 0 || !pSys) {
        return;
    }
    const bool now = CfgFlagChk(pSys, CFG_AIM_REVERSE) != 0;
    if (now == (invert != 0)) {
        return;
    }
    if (invert) {
        CfgFlagOn(pSys, CFG_AIM_REVERSE);
    } else {
        CfgFlagOff(pSys, CFG_AIM_REVERSE);
    }
    re4_log("aim: vertical aiming %s (%s)", invert ? "inverted" : "normal", why);
}

void hook(unsigned)
{
    if (gPending.exchange(false)) {
        apply("the app's switch");
    }
}

// For tests on the PC: RE4_TEST_AIM=bits at the start, as the app's re4_core_set_aim (bit 1 auto aim, bit 2
// always run, bit 5 vibration sent with bit 4 on, bits 8.. the speed; 0 there: 100 %), applied at the first game
// frame
struct StartSetting {
    StartSetting()
    {
        if (const char* v = getenv("RE4_TEST_AIM")) {
            const int bits = (int) strtoul(v, 0, 0);  // strtoul: bit 31 (the knife parry) on 32-bit longs
            const int speed = (bits >> 8) & 0x1FF;  // (1.1.8: bits 8..16; at most 300)
            gSpeed = speed >= 50 && speed <= 300 ? speed : 100;
            gFov = fovOf(bits);
            gInvert = bits & 1;
            gLock = (bits >> 1) & 1;
            gRun = (bits & 4) != 0;
            gFar = (bits & 8) != 0;
            gVib = (bits & 0x20) ? (bits >> 4) & 1 : -1;
            re4_health_bars_set((bits >> 20) & 1);
            re4_stack_items_set((bits >> 21) & 3);
            re4_bloody_set((bits >> 23) & 1);
            re4_merchant_all_set((bits >> 6) & 3);
            re4_rapid_fire_set((bits >> 30) & 1);
            re4_rapid_knife_set((bits >> 19) & 1);
            re4_parry_set((bits >> 31) & 1);
            re4_first_person_set((bits >> 18) & 1);
            gHooked = true;
            gPending = true;
            re4_add_frame_hook(hook);
        }
    }
} gStartSetting;

// For tests on the PC: RE4_TEST_QUICK_RELOAD="F[,F...]": at PADRead frame F the app's reload without aiming
unsigned gQuickTest[8];
int gQuickTests;

void quickHook(unsigned frame)
{
    for (int i = 0; i < gQuickTests; i++) {
        if (gQuickTest[i] == frame) {
            re4_log("aim: RE4_TEST_QUICK_RELOAD at frame %u", frame);
            gReloadAt.store(nowMs());
        }
    }
}

struct QuickTest {
    QuickTest()
    {
        const char* v = getenv("RE4_TEST_QUICK_RELOAD");
        for (const char* p = v; p && *p && gQuickTests < 8;) {
            gQuickTest[gQuickTests++] = (unsigned) strtoul(p, 0, 10);
            p = strchr(p, ',');
            p = p ? p + 1 : 0;
        }
        if (gQuickTests) {
            re4_add_frame_hook(quickHook);
        }
    }
} gQuickTestSetting;

}  // namespace

extern "C" {

// The app (core_api.cpp re4_core_set_aim): bit 0 "Invert vertical", bit 1 "Auto aim", bit 2 "Always run",
// bit 3 "Far camera", bit 4 the game's vibration on with bit 5 set (1.1.0; bit 5 clear: the game's own switch), bits 6/7
// the cheats "All weapons" / "All tune-ups at the merchant" (1.1.3, runtime/cheats.cpp, patch 0259),
// bits 8..16 the aim speed in percent (at most 300), bit 19 "Rapid fire" for the knife (1.1.8, runtime/rapid_fire.cpp,
// patch 0265; until 1.1.7 the speed's last bit, never set), bit 20 "Enemy health bars" (1.1.0, runtime/health_bars.cpp), bits 21..22 the cheat
// "Stack items" (1.1.0, runtime/cheats.cpp, patch 0254: 0 Standard, 1 250, 2 500, 3 999), bit 23 the cheat "Bloody mode"
// (1.1.3, runtime/bloody.cpp, patch 0258), bits 24..29
// "Field of view" (degrees + 32; 0.98.4), bit 30 "Rapid fire" (1.1.6, runtime/rapid_fire.cpp, patch 0263), bit 31
// "Knife parry" (1.1.8, runtime/parry.cpp, patch 0264). Any thread.
static std::atomic<int> gSurvival(0);  // "Survival" in The Mercenaries, bit 17 of the aim bits
int re4_survival(void)
{
    return gSurvival.load(std::memory_order_relaxed);
}

// "Auto-pickup" (bit 0) and "Slow motion (head)" (bit 1): one word from the app (re4_core_set_extras, patch 0901)
static std::atomic<int> gExtras(0);
static int gSlowLeft = 0;   // frames of slow motion left
static u32 gSlowLast = 0;   // Frame_cnt of the last one
static bool gSlowSeen = false;
int re4_extras_pickup(void)
{
    return gExtras.load(std::memory_order_relaxed) & 1;
}
void re4_core_set_extras(int mask)
{
    gExtras.store(mask & 3);
}
// patch 0901, em10.cpp Dm_Head: a head shot stagger begins; the game's own slow motion (STA_SLOW: Leon at 0.6, the
// rest every third frame) for 40 frames, then at least 150 frames before the next
void re4_headshot_slowmo(void)
{
    if (!(gExtras.load(std::memory_order_relaxed) & 2) || !pG || gSlowLeft > 0 || StaFlagChk(pG, STA_SLOW)) {
        return;
    }
    if (gSlowSeen && (u32) (pG->Frame_cnt - gSlowLast) < 150) {
        return;
    }
    gSlowSeen = true;
    gSlowLast = pG->Frame_cnt;
    gSlowLeft = 40;
    StaFlagOn(pG, STA_SLOW);
}
// patch 0901, the top of gameMainLoop
void re4_extras_frame(void)
{
    if (gSlowLeft > 0) {
        if (--gSlowLeft == 0 || !(gExtras.load(std::memory_order_relaxed) & 2)) {
            gSlowLeft = 0;
            StaFlagOff(pG, STA_SLOW);
        }
    }
}

// "Enemy ammo" (patch 0902, em_sub.cpp: the three places that make an enemy's drop): the ammo an enemy drops is
// another kind. Mode 0 as the game, 1 the ammo of the weapon in the hand, 2 the ammo of a weapon Leon has (by chance),
// 3 one kind (gAmmoType: the ammo of weapon kAmmoRep[type]). The count keeps its share of the stack: n * max(new) / max(old).
static std::atomic<int> gAmmoMode(0), gAmmoType(0);
static const u16 kAmmoRep[8] = {0x23, 0x2C, 0x2E, 0x29, 0x30, 0x36, 0x34, 0x37};  // handgun, shotgun, rifle, magnum, TMP, bowgun, Chicago, Handcannon
static unsigned gAmmoRnd = 2463534242u;
void re4_core_set_ammo_drop(int mode, int type)
{
    gAmmoMode.store(mode < 0 || mode > 3 ? 0 : mode);
    gAmmoType.store(type < 0 || type > 7 ? 0 : type);
}
static int ammoOfWeapon(int weaponId, int bulletType)
{
    if (weaponId < 0 || weaponId > 0xFE || itemType((ITEM_ID) weaponId) != 1) {
        return -1;
    }
    const int b = WeaponId2BulletId((ITEM_ID) weaponId, bulletType);
    return b >= 0 && b <= 0xFE && itemType((ITEM_ID) b) == 2 ? b : -1;
}
extern "C" void re4_drop_ammo(int* id, int* num)
{
    const int mode = gAmmoMode.load(std::memory_order_relaxed);
    if (mode <= 0 || !id || !num || *id < 0 || *id > 0xFE || itemType((ITEM_ID) *id) != 2) {
        return;
    }
    int pick = -1;
    if (mode == 1) {
        cItem* w = ItemMgr.weapon();
        pick = ammoOfWeapon(ItemMgr.weaponId(), w ? w->getBulletType() : 0);
    } else if (mode == 2) {
        int found[24], n = 0;
        for (int wid = 0; wid <= 0xFE && n < 24; wid++) {
            if (itemType((ITEM_ID) wid) != 1) {
                continue;
            }
            cItem* p = ItemMgr.search((u16) wid);
            if (!p) {
                continue;
            }
            const int b = ammoOfWeapon(wid, p->getBulletType());
            bool dup = false;
            for (int i = 0; i < n; i++) {
                dup = dup || found[i] == b;
            }
            if (b >= 0 && !dup) {
                found[n++] = b;
            }
        }
        if (n > 0) {
            gAmmoRnd ^= gAmmoRnd << 13;
            gAmmoRnd ^= gAmmoRnd >> 17;
            gAmmoRnd ^= gAmmoRnd << 5;
            pick = found[gAmmoRnd % (unsigned) n];
        }
    } else {
        pick = ammoOfWeapon(kAmmoRep[gAmmoType.load(std::memory_order_relaxed)], 0);
    }
    if (pick < 0 || pick == *id) {
        return;
    }
    const long maxOld = itemMaxNum((ITEM_ID) *id), maxNew = itemMaxNum((ITEM_ID) pick);
    long n = maxOld > 0 ? ((long) *num * maxNew + maxOld / 2) / maxOld : (long) *num;
    n = n < 1 ? 1 : (n > maxNew && maxNew > 0 ? maxNew : n);
    *id = pick;
    *num = (int) n;
}

// "Randomizer" (villageNight4, patch 0903): objects of the world and of drops become other ones, and a weapon picked up has
// random tune levels. Mode 1 keeps the kind (ammo for ammo, herb for herb, weapon for weapon); mode 2 is chaos: weapons,
// ammo and healing mix. Keys, treasures, files, money and everything else are never touched, so the story cannot be blocked.
// World items (sceAtSetItem) are chosen from the seed, the room and the place, so the same seed gives the same result and
// the same item stays the same one every frame; the drops of boxes, barrels and enemies (SceAtCreateItemAt) are random.
static std::atomic<int> gRandObj(0), gRandStat(0), gRandSeed(1);
static unsigned gRandState = 88172645u;
static const u16 kRandWeapons[] = {0x21, 0x23, 0x25, 0x27, 0x29, 0x2A, 0x2C, 0x2D, 0x2E, 0x2F, 0x30, 0x36};
static const u16 kRandAmmo[] = {0x04, 0x20, 0x18, 0x07, 0x00, 0x46, 0x72};
static const u16 kRandHeal[] = {0x01, 0x05, 0x06, 0x08, 0x09, 0x0A, 0x0E};

void re4_core_set_randomizer(int flags, int seed)
{
    gRandObj.store((flags & 3) > 2 ? 0 : (flags & 3));
    gRandStat.store((flags >> 2) & 1);
    gRandSeed.store(seed);
}

static unsigned randMix(unsigned h)
{
    h ^= h >> 16;
    h *= 0x7feb352du;
    h ^= h >> 15;
    h *= 0x846ca68bu;
    h ^= h >> 16;
    return h;
}

static unsigned randNext()
{
    gRandState ^= gRandState << 13;
    gRandState ^= gRandState >> 17;
    gRandState ^= gRandState << 5;
    return gRandState;
}

static int randKind(int id)  // 1 weapon, 2 ammo, 3 healing, 0 untouchable
{
    for (u16 w : kRandWeapons) {
        if (w == id) return 1;
    }
    for (u16 a : kRandAmmo) {
        if (a == id) return 2;
    }
    for (u16 h : kRandHeal) {
        if (h == id) return 3;
    }
    return 0;
}

// fixed = 1: from the hash alone (world items); 0: a fresh random one (drops). pos: the item's position (or null)
extern "C" void re4_rand_item(int* id, int* num, const float* pos, int fixed)
{
    const int mode = gRandObj.load(std::memory_order_relaxed);
    if (mode <= 0 || !id || !num || *id < 0 || *id > 0xFE) {
        return;
    }
    const int kind = randKind(*id);
    if (kind == 0) {
        return;
    }
    unsigned h;
    if (fixed && pos) {
        h = randMix((unsigned) gRandSeed.load(std::memory_order_relaxed) * 2654435761u ^ (unsigned) pG->room_id * 40503u ^
                    (unsigned) (int) (pos[0] / 10.0f) * 73856093u ^ (unsigned) (int) (pos[2] / 10.0f) * 19349663u);
    } else {
        h = randNext();
    }
    int to = kind;
    if (mode == 2) {
        const unsigned r = h % 100u;
        to = r < 25 ? 1 : (r < 65 ? 2 : 3);
    }
    h = randMix(h + 0x9e3779b9u);
    int pick;
    if (to == 1) {
        pick = kRandWeapons[h % (sizeof(kRandWeapons) / sizeof(kRandWeapons[0]))];
    } else if (to == 2) {
        pick = kRandAmmo[h % (sizeof(kRandAmmo) / sizeof(kRandAmmo[0]))];
    } else {
        pick = kRandHeal[h % (sizeof(kRandHeal) / sizeof(kRandHeal[0]))];
    }
    int n = 1;
    if (to == 2) {
        const long maxNew = itemMaxNum((ITEM_ID) pick), def = itemDefNum((ITEM_ID) pick) > 0 ? itemDefNum((ITEM_ID) pick) : 10;
        long c = def * (long) (1 + (int) ((h >> 8) % 3u));
        n = (int) (maxNew > 0 && c > maxNew ? maxNew : c);
    }
    *id = pick;
    *num = n;
}

// The new weapon in the inventory gets random tune levels (power, speed, reload, capacity), each from 0 to the weapon's top.
extern "C" int re4_rand_get(int id, int num)
{
    const int r = ItemMgr.get((ITEM_ID) id, num);
    if (!r || !gRandStat.load(std::memory_order_relaxed) || id < 0 || id > 0xFE || itemType((ITEM_ID) id) != 1 || id == 0x34 ||
        id == 0x40) {
        return r;
    }
    cItem* p = ItemMgr.newbie();
    if (!p || p->id != id) {
        return r;
    }
    int lv[4];
    for (int t = 0; t < 4; t++) {
        const int top = WeaponId2MaxLevel((ITEM_ID) id, t);
        lv[t] = top > 1 ? (int) (randNext() % (unsigned) top) : 0;
    }
    p->setPowerLevel(lv[0]);
    p->setSpeedLevel(lv[1]);
    p->setReloadLevel(lv[2]);
    p->setBulletLevel(lv[3]);
    const unsigned n = WeaponId2ChargeNum((ITEM_ID) id, lv[3] + 1);
    p->bullet = (u16) ((p->bullet & 0xE000) | (n & 0x1FFF));
    return r;
}


// "Achievements" (villageNight4): the app asks for the game's own counters now and then (re4_core_stats) and keeps the
// achievements itself. out[0] kills, [1] shots that hit, [2] shots fired, [3] pesetas in hand, [4] seconds played,
// [5] the chapter (1 village, 2 castle, 3 island; 0 elsewhere), [6] max life, [7] 1 while a game runs. Returns 8.
struct cPlayer;
extern cPlayer* pPL;  // game: the player (include/em.h)

int re4_core_stats(int* out, int max)
{
    if (!out || max < 8) {
        return 0;
    }
    for (int i = 0; i < 8; i++) {
        out[i] = 0;
    }
    if (!pG || !pPL) {
        return 8;
    }
    out[0] = (int) pG->g_kill_cnt;
    out[1] = (int) pG->g_hit_cnt;
    out[2] = (int) pG->g_shot_cnt;
    out[3] = (int) pG->peseta;
    out[4] = (int) pG->play_time;
    const int stage = (int) (pG->room_id >> 8);
    out[5] = stage >= 1 && stage <= 3 ? stage : 0;
    out[6] = (int) (s16) pG->pl_life_max;
    out[7] = 1;
    return 8;
}


void re4_aim_set(int bits)
{
    gSurvival.store((bits >> 17) & 1);
    re4_rapid_fire_set((bits >> 30) & 1);
    re4_rapid_knife_set((bits >> 19) & 1);
    re4_parry_set((bits >> 31) & 1);
    re4_first_person_set((bits >> 18) & 1);
    re4_health_bars_set((bits >> 20) & 1);
    re4_stack_items_set((bits >> 21) & 3);
    re4_bloody_set((bits >> 23) & 1);
    re4_merchant_all_set((bits >> 6) & 3);
    int speed = (bits >> 8) & 0x1FF;  // (1.1.8) bits 8..16 (at most 300); bit 19 the knife's "Rapid fire"
    if (speed < 50) speed = 50;
    if (speed > 300) speed = 300;
    const int invert = bits & 1;
    const int lock = (bits >> 1) & 1;
    const bool run = (bits & 4) != 0;
    const bool far = (bits & 8) != 0;
    const bool inverted = gInvert.exchange(invert) != invert;
    const bool faster = gSpeed.exchange(speed) != speed;
    const bool locked = gLock.exchange(lock) != lock;
    const bool ran = gRun.exchange(run) != run;
    const bool farther = gFar.exchange(far) != far;
    const int fov = fovOf(bits);
    const bool wider = gFov.exchange(fov) != fov;
    const int vib = (bits & 0x20) ? (bits >> 4) & 1 : -1;
    if (gVib.exchange(vib) != vib) {
        re4_log("pad: the app's vibration %s", vib < 0 ? "not sent (the game's own switch)" : vib ? "on" : "off");
    }
    if (inverted || faster || locked || ran || farther || wider) {
        re4_log("aim: stick aiming %s, speed %d %%, auto aim %s, always run %s, far camera %s, field of view %+d degrees",
                invert ? "inverted" : "normal", speed, lock ? "on" : "off", run ? "on" : "off", far ? "on" : "off", fov);
    }
    if (!gHooked.exchange(true)) {
        re4_add_frame_hook(hook);
    }
    gPending.store(true);
}

// Patch 0171 (cam_qfps.cpp): the shoulder camera further back while walking and standing.
int re4_far_camera(void)
{
    return gFar.load(std::memory_order_relaxed) ? 1 : 0;
}

// Patch 0205 (cam_qfps.cpp): degrees added to the shoulder camera's vertical field of view (0: as the game).
f32 re4_fov_offset(void)
{
    return (f32) gFov.load(std::memory_order_relaxed);
}

// Patch 0151: the factor of the stick's turn while aiming (1: as the game).
f32 re4_aim_speed(void)
{
    return (f32) gSpeed.load(std::memory_order_relaxed) / 100.0f;
}

// Patch 0156 (player.cpp): the run key as Leon's walk and run routines see it; with "Always run" turned
// around (run without it, walk while it is held).
int re4_run_held(int held)
{
    return gRun.load(std::memory_order_relaxed) ? !held : held != 0;
}

// Patch 0188 (OptionScreen::quit, game thread): the game's own options set "reverse"; that is the app's
// "Invert vertical" from now on, and the app keeps it (re4_aim_from_game).
void re4_aim_options_closed(void)
{
    if (!pSys || gPending.load()) {
        return;
    }
    // "vibration" too (1.1.0): the app's "Vibration" becomes Off, or Auto when it was Off
    const int vib = CfgFlagChk(pSys, CFG_VIBRATION) != 0;
    const int sent = gVib.load();
    if (sent >= 0 && sent != vib) {
        gVib = vib;
        gVibFromGame = vib;
        re4_log("pad: the game's vibration %s (the game's own options; the app keeps it)", vib ? "on" : "off");
    }
    const int now = CfgFlagChk(pSys, CFG_AIM_REVERSE) != 0;
    if (gInvert.load() == now) {
        return;
    }
    gInvert = now;
    gFromGame = now;
    re4_log("aim: vertical aiming %s (the game's own options; the app keeps it)", now ? "inverted" : "normal");
}

// The app (core_api.cpp re4_core_aim_from_game): -1, or the game's own choice since the last call (0 / 1).
int re4_aim_from_game(void)
{
    return gFromGame.exchange(-1);
}

// The app (core_api.cpp re4_core_vibration_from_game): -1, or the game's own "vibration" since the last call.
int re4_vibration_from_game(void)
{
    return gVibFromGame.exchange(-1);
}

// The app (core_api.cpp re4_core_quick_reload, any thread): the keyboard's reload key without the aim
void re4_quick_reload_request(void)
{
    gReloadAt.store(nowMs());
}

// Patch 0241 (cPlayer::keyReload, game thread): 1 once for a request of the last half second (one pressed during a
// scene or a menu lapses); PlReloadDirect as the game's control type 1 sets it (1 without the aim key: direct)
int re4_quick_reload_take(int aimHeld)
{
    const long at = gReloadAt.load();
    if (at < 0) {
        return 0;
    }
    gReloadAt.store(-1);
    if (nowMs() - at > 500) {
        return 0;
    }
    if (gReloadLines < 30) {
        gReloadLines++;
        re4_log("aim: reload without aiming asked (the keyboard), %s", aimHeld ? "while aiming" : "direct");
    }
    return 1;
}

// After the system file was read into pSys (game thread): the app's switch, not the saved one.
void re4_aim_after_card(void)
{
    apply("the app's switch over the system file");
}

}  // extern "C"
