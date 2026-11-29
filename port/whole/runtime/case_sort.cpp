// Modification, "Sort case" (the app's Cheats & Mods, action 11; runtime/cheats.cpp): the attache case's items are
// laid out again by the case's own rules (game/puzzle.cpp). Only their places and turns change; the spare board's
// items stay. Called on the game thread, outside the sub screens.
#include "types.h"
#include "item.h"
#include "puzzle.h"

#include <stdlib.h>
#include <string.h>

extern "C" void re4_log(const char* fmt, ...);

namespace {

const int kMax = 128;

struct Entry {
    pzlPiece* p;
    int w, h;  // the size lying flat
    int group;
    int id;
};

int gPlan;  // the plan being tried (compare)

// weapons first, then their parts, ammunition, and the rest by type
int group(int id)
{
    const int type = itemType(id);
    if (type == 1 || type == 3) return 0;
    if (type == 9) return 1;
    if (type == 2) return 2;
    return 3 + type;
}

int compare(const void* a, const void* b)
{
    const Entry& x = *(const Entry*) a;
    const Entry& y = *(const Entry*) b;
    const int areaX = x.w * x.h, areaY = y.w * y.h;
    // plans 0, 1: by kind, then big to small; the others: space first
    if (gPlan < 2 && x.group != y.group) return x.group - y.group;
    if (gPlan == 4 || gPlan == 5) {
        if (x.h != y.h) return y.h - x.h;
        if (x.w != y.w) return y.w - x.w;
    }
    if (areaX != areaY) return areaY - areaX;
    if (x.h != y.h) return y.h - x.h;
    if (x.group != y.group) return x.group - y.group;
    return x.id - y.id;
}

// The first free place of `p`, row by row (or column by column), lying flat first, then upright.
bool place(pzlBoard* board, pzlPiece* p, bool columns)
{
    const int bw = board->size_x(), bh = board->size_y();
    for (int turn = 0; turn < 2; turn++) {
        p->orientation(turn);
        const int sx = p->size_x(), sy = p->size_y();
        const int w = abs(sx), h = abs(sy);
        const int outer = columns ? bw : bh, inner = columns ? bh : bw;
        for (int i = 0; i < outer; i++) {
            for (int j = 0; j < inner; j++) {
                const int col = columns ? i : j, row = columns ? j : i;
                if (col + w > bw || row + h > bh) {
                    continue;
                }
                // a turned piece counts its cells from its other edge (negative size)
                p->set_ver0_x((f32) (sx > 0 ? col : col + w - 1));
                p->set_ver0_y((f32) (sy > 0 ? row : row + h - 1));
                if (board->putPiece(p)) {
                    return true;
                }
            }
        }
    }
    return false;
}

}  // namespace

// 1 sorted, -1 no layout found with every item (nothing changed)
int re4_case_sort(int size)
{
    alignas(pzlPlayer) static unsigned char memory[sizeof(pzlPlayer)];
    memset(memory, 0, sizeof(memory));
    pzlPlayer* pl = reinterpret_cast<pzlPlayer*>(memory);
    if (!pl->init(size)) {
        return -1;
    }
    pzlBoard* board = pl->boardPtr();
    static Entry list[kMax];
    int n = 0;
    for (int i = 0; i < pl->pieceMax() && n < kMax; i++) {
        pzlPiece* p = pl->pieceAt(i);
        if (!p->isAlive() || !board->search(p)) {
            continue;
        }
        p->orientation(0);
        const int a = abs(p->size_x()), b = abs(p->size_y());
        p->orientation((s8) p->item->orient);
        list[n++] = Entry{p, a > b ? a : b, a > b ? b : a, group(p->item->id), p->item->id};
    }
    for (int i = 0; i < n; i++) {
        board->rmPiece(list[i].p);
    }
    int result = -1;
    // the neatest plan first, then denser ones for a full case
    for (gPlan = 0; gPlan < 8 && result != 1; gPlan++) {
        qsort(list, n, sizeof(Entry), compare);
        int done = 0;
        while (done < n && place(board, list[done].p, (gPlan & 1) != 0)) {
            done++;
        }
        if (done == n) {
            result = 1;
            re4_log("case: sorted, %d items (plan %d, case size %d)", n, gPlan, size);
            pl->save();
        } else {
            for (int i = 0; i < done; i++) {
                board->rmPiece(list[i].p);
            }
        }
    }
    if (result != 1) {
        re4_log("case: not sorted, no layout for %d items (case size %d); nothing changed", n, size);
    }
    pl->quit();
    return result;
}
