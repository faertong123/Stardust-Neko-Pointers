// Exercise the real file loader without installing the mod or changing desktop settings.
#include <windows.h>
#include <windhawk_utils.h>
#include <cstdio>

static int overridePx;
static UINT creationMode;
using ScalingFn = UINT (WINAPI*)(UINT);
static ScalingFn scaling;

static HANDLE WINAPI ObserveLoad(HINSTANCE module, LPCWSTR file, UINT kind, int cx, int cy, UINT flags) {
    if (scaling) {
        creationMode = scaling(2);  // Query by swapping, then restore before loading.
        scaling(creationMode);
    }
    return LoadImageW(module, file, kind, cx, cy, flags);
}

#define Wh_GetIntSetting(key) overridePx
#define LoadImageW ObserveLoad
#include "../windhawk/stardust-neko-extra-cursors.wh.cpp"
#undef LoadImageW
#undef Wh_GetIntSetting

static int Width(HCURSOR cursor) {
    ICONINFO info{};
    if (!cursor || !GetIconInfo(cursor, &info)) return -1;
    BITMAP bm{};
    GetObjectW(info.hbmColor ? info.hbmColor : info.hbmMask, sizeof(bm), &bm);
    if (info.hbmMask) DeleteObject(info.hbmMask);
    if (info.hbmColor) DeleteObject(info.hbmColor);
    return bm.bmWidth;
}

int wmain(int argc, wchar_t** argv) {
    if (argc != 2) return 1;
    scaling = GetSetThreadCursorCreationScaling();
    const UINT old = scaling ? scaling(144) : 0;
    const int native = Width(LoadCursorW(nullptr, IDC_ARROW));
    HCURSOR automatic = nullptr;
    for (int requested : {0, native, 64, 0}) {
        creationMode = 0;
        overridePx = requested;
        const auto cursor = LoadCursorFromSource(argv[1]);
        const int actual = Width(cursor);
        const UINT restored = scaling ? scaling(144) : 0;
        const int expected = requested ? requested : native;
        const UINT expectedMode = requested ? 1 : 2;
        printf("override=%d native=%d loaded=%d mode=%u restored=%u\n",
               requested, native, actual, creationMode, restored);
        if (actual <= 0 || actual != expected || (scaling && restored != 144)) return 2;
        if (scaling && creationMode && creationMode != expectedMode) return 3;
        if (!automatic) automatic = cursor;
        if ((cursor == automatic) != (requested == 0)) return 4;
    }
    if (scaling) scaling(old);
    return 0;
}
