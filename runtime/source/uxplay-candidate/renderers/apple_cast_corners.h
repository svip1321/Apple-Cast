#pragma once
#include <math.h>

/* Fitted to the outer silhouette in the supplied rear view. */
#define APPLE_CAST_CORNER_EXPONENT 2.76
static inline double apple_cast_corner_extent(int w, int h) {
    return (w < h ? w : h) * (173.0 / 764.0);
}
