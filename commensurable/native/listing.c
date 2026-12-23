/* The vertices of a new layer, listed in integers: the inner loop of Step 4.

   The same search as LayerSearch._bounded_block in ../layers.py (read the explanation there): the same tests, the same order of the
   results, the same memory of the states without a solution, whose keys are compared exactly. The results are given in portions: listing_next
   goes on from the place where it stopped. There are no global variables, so several listings can be open at the same time.

   The integers have 128 bits; the Python side opens a listing only if no product can be larger than 2^126.
   Compile with build_native.py (clang or gcc; the compiler of Microsoft has no integers of 128 bits). */
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

#ifdef _WIN32
#define API __declspec(dllexport)
#else
#define API __attribute__((visibility("default")))
#endif

#define VERSION 1
#define ENDS 16                 /* kinds of open ends */
#define WAVES 8                 /* boundary waves, v */
#define PAIRS 36                /* pairs v <= w */
#define DEPTH 64                /* new vertices */
#define VALENCE 128
#define FAILED 400000           /* states which are remembered */
#define MEMORY 100000000        /* bytes for their keys */

typedef __int128 big;
typedef int64_t word;
typedef int (*question)(void);  /* is the search to be stopped? */

typedef struct {                /* a state: which ends are left, what they have to give, and the choice of the next vertex */
    int8_t ends[ENDS], column[ENDS], others[ENDS];
    int count, budget, first, good, has_before, before_nu, compared, started, number, nu, high;
    int8_t before[ENDS];
    word s[ENDS + 1][WAVES];    /* s[i]: the sum over the ends before i */
    big goal[PAIRS], bound[PAIRS], product[PAIRS];
    int key_size;
    uint64_t hash;
    unsigned char key[2 * ENDS + 8 + 16 * PAIRS];
} state;

typedef struct { uint64_t hash; size_t at; int size, budget; } entry;       /* size = 0: free */

typedef struct {
    int size, width, pairs, diagonals, cap, depth, stopped, finished;
    int pv[PAIRS], pw[PAIRS], dq[PAIRS], dv[PAIRS];
    word steps[ENDS][WAVES], squares[ENDS][WAVES];
    big multiple, part[VALENCE + 1];
    word ticks, work;
    question stop;
    entry *table;
    size_t places, entries, used, room;
    unsigned char *keys;
    int most;                   /* the largest number of the new vertices */
    state states[];
} listing;

/* -- the memory of the states without a solution ------------------------------------------- */
static uint64_t mix(const unsigned char *p, int n) {
    uint64_t h = 0x9e3779b97f4a7c15ULL ^ (uint64_t)n, x;
    for (; n >= 8; n -= 8, p += 8) {
        memcpy(&x, p, 8);
        h = (h ^ x) * 0xff51afd7ed558ccdULL;
        h ^= h >> 32;
    }
    for (; n; n--, p++) h = (h ^ *p) * 0x100000001b3ULL;
    return h ^ (h >> 29);
}

static entry *look(listing *a, const unsigned char *key, int size, uint64_t hash) {
    size_t i = hash & (a->places - 1);
    while (a->table[i].size && !(a->table[i].hash == hash && a->table[i].size == size && !memcmp(a->keys + a->table[i].at, key, size)))
        i = (i + 1) & (a->places - 1);
    return a->table + i;
}

static void remember(listing *a, const state *f) {
    entry *e = look(a, f->key, f->key_size, f->hash);
    if (e->size) {
        e->budget = f->budget;
        return;
    }
    if (a->entries >= FAILED || a->used + f->key_size > MEMORY) return;
    if (a->used + f->key_size > a->room) {
        size_t room = 2 * a->room + f->key_size;
        unsigned char *keys = realloc(a->keys, room);
        if (!keys) return;                                  /* nothing is lost: the state is only not remembered */
        a->keys = keys;
        a->room = room;
    }
    memcpy(a->keys + a->used, f->key, f->key_size);
    e->hash = f->hash;
    e->at = a->used;
    e->size = f->key_size;
    e->budget = f->budget;
    a->used += f->key_size;
    if (2 * ++a->entries > a->places) {
        size_t places = 2 * a->places, i, j;
        entry *table = calloc(places, sizeof(entry));
        if (!table) {
            a->entries = FAILED;
            return;
        }
        for (i = 0; i < a->places; i++)
            if (a->table[i].size) {
                for (j = a->table[i].hash & (places - 1); table[j].size; j = (j + 1) & (places - 1)) ;
                table[j] = a->table[i];
            }
        free(a->table);
        a->table = table;
        a->places = places;
    }
}

/* -- the search ------------------------------------------------------------------------------ */
/* An upper bound of sum s_v^2 / nu, nu >= 2 and nu >= the number of the ends at the vertex (times 2). */
static big largest(const listing *a, const int8_t *ends, int v) {
    big total = 0, once = 0;
    int number = 0, i;
    for (i = 0; i < a->size; i++)
        if (ends[i] && a->steps[i][v]) {
            number += ends[i];
            once += (big)ends[i] * a->steps[i][v];
            total += (big)ends[i] * a->squares[i][v];
        }
    return number <= 2 ? once * once : 2 * total;
}

/* Prepares the state number a->depth (ends, count, goal, budget are given). 1: a result, 0: no solution, 2: it has to be searched. */
static int enter(listing *a) {
    state *f = a->states + a->depth;
    int i, k, q, most, scale;
    unsigned char *p = f->key;
    entry *e;
    a->ticks++;
    a->work++;
    if (!f->count) {
        for (q = 0; q < a->pairs; q++)
            if (f->goal[q]) return 0;
        return 1;
    }
    if (f->count > f->budget || a->depth == a->most) return 0;
    for (f->first = 0; !f->ends[f->first]; f->first++) ;
    f->has_before = 0;                                      /* the order of the vertices does not matter */
    if (a->depth && f[-1].first == f->first) {
        f->has_before = 1;
        f->before_nu = f[-1].nu;
        memcpy(f->before, f[-1].column, ENDS);
    }
    memcpy(p, f->ends, a->size);
    p += a->size;
    memcpy(p, f->goal, sizeof(big) * a->pairs);
    p += sizeof(big) * a->pairs;
    if (f->has_before) {
        *p++ = (unsigned char)f->before_nu;
        memcpy(p, f->before, a->size);
        p += a->size;
    }
    f->key_size = (int)(p - f->key);
    f->hash = mix(f->key, f->key_size);
    e = look(a, f->key, f->key_size, f->hash);
    if (e->size && e->budget >= f->budget) return 0;
    f->good = 0;
    most = f->count * a->cap < f->budget ? f->count * a->cap : f->budget;
    for (k = 0; k < a->diagonals; k++) {                    /* (sum s)^2 / sum nu <= sum s^2 / nu <= largest, sum s^2 / nu >= sum s^2 / cap */
        big once = 0, total = 0, goal = f->goal[a->dq[k]];
        int number = 0, v = a->dv[k];
        for (i = 0; i < a->size; i++)
            if (f->ends[i] && a->steps[i][v]) {
                number += f->ends[i];
                once += (big)f->ends[i] * a->steps[i][v];
                total += (big)f->ends[i] * a->squares[i][v];
            }
        if (once * once * a->multiple > goal * most || total * a->multiple > goal * a->cap
            || 2 * goal > (number <= 2 ? once * once : 2 * total) * a->multiple) {
            remember(a, f);
            return 0;
        }
    }
    scale = f->budget < a->cap ? f->budget : a->cap;
    for (q = 0; q < a->pairs; q++) f->bound[q] = f->goal[q] * scale / a->multiple;
    memset(f->column, 0, ENDS);
    memset(f->s, 0, sizeof f->s);
    f->started = 0;
    f->nu = 0;
    f->high = -1;
    return 2;
}

/* One end more of the kind i at the new vertex, none of the later kinds. */
static int add(const listing *a, state *f, int i) {
    word *s = f->s[i + 1];
    int v, q, k;
    if (f->column[i] == f->ends[i]) return 0;
    for (v = 0; v < a->width; v++) s[v] += a->steps[i][v];
    for (q = 0; q < a->pairs; q++)
        if ((big)s[a->pv[q]] * s[a->pw[q]] > f->bound[q]) return 0;
    f->column[i]++;
    for (k = i + 2; k <= a->size; k++) memcpy(f->s[k], s, sizeof f->s[0]);
    return 1;
}

/* The next choice of the ends at the new vertex, and the bounds of its valence. */
static int next_column(listing *a, state *f) {
    int i, k, q, here = 0;
    big low, high;
    a->work++;
    if (!f->started) {
        f->started = 1;
        if (!add(a, f, f->first)) return 0;
    } else {
        for (i = a->size - 1; i >= f->first; i--) {
            if (add(a, f, i)) break;
            f->column[i] = 0;
            memcpy(f->s[i + 1], f->s[i], sizeof f->s[0]);
        }
        if (i < f->first) return 0;
    }
    f->compared = -1;
    if (f->has_before) {
        f->compared = memcmp(f->column, f->before, a->size);
        if (f->compared > 0) return 0;                      /* the later ones are larger, too */
    }
    for (i = 0; i < a->size; i++) {
        here += f->column[i];
        f->others[i] = (int8_t)(f->ends[i] - f->column[i]);
    }
    f->number = f->count - here;
    low = here > 2 ? here : 2;
    high = f->budget - f->number < a->cap ? f->budget - f->number : a->cap;
    for (q = 0; q < a->pairs; q++) {
        big product = f->product[q] = (big)f->s[a->size][a->pv[q]] * f->s[a->size][a->pw[q]];
        if (product) {
            big least = (product * a->multiple + f->goal[q] - 1) / f->goal[q];
            if (least > low) low = least;
        }
    }
    if (f->number)
        for (k = 0; k < a->diagonals; k++) {                /* the other ends must be able to give what is left */
            big need = 2 * f->goal[a->dq[k]] - largest(a, f->others, a->dv[k]) * a->multiple;
            if (need > 0) {
                big bound = 2 * f->product[a->dq[k]] * a->multiple / need;
                if (bound < high) high = bound;
            }
        }
    if (f->compared == 0 && f->before_nu < high) high = f->before_nu;
    f->high = (int)high;
    f->nu = low > high ? f->high : (int)low - 1;
    return 1;
}

/* Writes the next results (at most ``limit``) to ``out``: the number of the vertices, then for every vertex its valence, the numbers of the ends,
   and s. ``room``: the size of out. Returns the number of the results; a->finished: there are no more. -1: stopped. */
API int listing_next(listing *a, word *out, word room, int limit, word *length, word *ticks) {
    word at = 0, ask = a->work + 100000, largest_result = 1 + (word)a->most * (1 + a->size + a->width);
    word before = a->ticks;
    int results = 0, q, i, k, answer;
    while (!a->finished && results < limit && at + largest_result <= room) {
        state *f = a->states + a->depth, *g = f + 1;
        if (a->work > ask) {
            ask = a->work + 100000;
            if (a->stop && a->stop()) {
                a->stopped = 1;
                break;
            }
        }
        if (f->nu >= f->high) {
            if (next_column(a, f)) continue;
            if (!f->good) remember(a, f);
            if (!a->depth) {
                a->finished = 1;
                break;
            }
            a->depth--;
            f[-1].good |= f->good;
            continue;
        }
        f->nu++;
        k = 0;
        for (q = 0; q < a->pairs; q++) {
            g->goal[q] = f->goal[q] - f->product[q] * a->part[f->nu];
            if (g->goal[q]) k = 1;
        }
        if (!f->number && k) continue;
        memcpy(g->ends, f->others, ENDS);
        g->count = f->number;
        g->budget = f->budget - f->nu;
        a->depth++;
        answer = enter(a);
        if (answer == 2) continue;
        if (answer == 1) {
            f->good = 1;
            out[at++] = a->depth;
            for (k = 0; k < a->depth; k++) {
                out[at++] = a->states[k].nu;
                for (i = 0; i < a->size; i++) out[at++] = a->states[k].column[i];
                for (i = 0; i < a->width; i++) out[at++] = a->states[k].s[a->size][i];
            }
            results++;
        }
        a->depth--;
    }
    *length = at;
    *ticks = a->ticks - before;
    return a->stopped ? -1 : results;
}

API int listing_finished(const listing *a) { return a->finished; }

API void listing_close(listing *a) {
    if (a) {
        free(a->table);
        free(a->keys);
        free(a);
    }
}

/* goal, multiple: pairs of numbers low, high with the value high * 2^62 + low. Returns NULL if something is too large. */
API listing *listing_open(int size, int width, int pairs, const int32_t *pv, const int32_t *pw, const word *steps, const int32_t *left,
                          const word *goal, const word *multiple, int cap, int budget, question stop) {
    listing *a;
    state *f;
    int i, v, q, answer, count = 0;
    if (size < 1 || size > ENDS || width < 1 || width > WAVES || pairs < 1 || pairs > PAIRS || cap < 1 || cap > VALENCE) return NULL;
    for (i = 0; i < size; i++) count += left[i];
    if (count < 1 || count > DEPTH) return NULL;
    a = calloc(1, sizeof(listing) + (count + 1) * sizeof(state));
    if (!a) return NULL;
    a->most = count;
    a->size = size;
    a->width = width;
    a->pairs = pairs;
    a->cap = cap;
    a->stop = stop;
    a->multiple = (big)multiple[1] * ((big)1 << 62) + multiple[0];
    for (i = 1; i <= cap; i++) a->part[i] = a->multiple / i;
    f = a->states;
    for (q = 0; q < pairs; q++) {
        a->pv[q] = pv[q];
        a->pw[q] = pw[q];
        if (pv[q] == pw[q]) {
            a->dq[a->diagonals] = q;
            a->dv[a->diagonals++] = pv[q];
        }
        f->goal[q] = (big)goal[2 * q + 1] * ((big)1 << 62) + goal[2 * q];
    }
    for (i = 0; i < size; i++) {
        f->ends[i] = (int8_t)left[i];
        f->count += left[i];
        for (v = 0; v < width; v++) {
            a->steps[i][v] = steps[i * width + v];
            a->squares[i][v] = a->steps[i][v] * a->steps[i][v];
        }
    }
    f->budget = budget;
    a->places = 256;
    a->room = 1 << 14;
    a->table = calloc(a->places, sizeof(entry));
    a->keys = malloc(a->room);
    if (!a->table || !a->keys) {
        listing_close(a);
        return NULL;
    }
    answer = enter(a);
    a->finished = answer != 2;
    return a;
}

API int listing_version(void) { return VERSION; }
