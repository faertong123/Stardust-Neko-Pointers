// ==WindhawkMod==
// @id              stardust-neko-extra-cursors
// @name            Stardust Neko Extra Cursors (Chromium, Explorer & OLE Drag-Drop)
// @description     Replaces Chromium/Electron hardcoded CSS & autoscroll cursors AND Windows OLE drag-and-drop (ole32.dll) / Explorer & Win32 splitter & autoscroll cursors (comctl32.dll, explorerframe.dll) with Stardust Neko Pointers 60fps/30fps .ani files. Based on Chromium Cursor Remap & ai-chan-pixel-cursors (MIT).
// @version         1.1.3
// @author          StardustNekoPointers (based on mazany & 114514Qwe-hue, MIT)
// @include         *
// @compilerOptions -lgdi32 -luser32 -ladvapi32
// @license         MIT
// ==/WindhawkMod==

// ==WindhawkModReadme==
/*
# Stardust Neko Extra Cursors (Chromium, Explorer & OLE Drag-Drop)

Adapted under MIT License from [chromium-cursor-remap](https://github.com/mazany) and [ai-chan-pixel-cursors](https://github.com/114514Qwe-hue/ai-chan-pixel-cursors).

Enables all **15 extended 60fps/30fps animated cursors** inside Chrome, Edge, VS Code, and other Chromium/Electron/CEF apps:
- Autoscroll: `PanCenter`, `PanUp`, `PanDown`, `PanLeft`, `PanRight`
- Dragging: `Grab`, `Grabbing`
- Resize / Table / Text: `ColResize`, `RowResize`, `Cell`, `VerticalText`
- Actions: `ZoomIn`, `ZoomOut`, `Copy`, `Alias`

Also takes over Windows system **OLE drag-and-drop** cursors (`ole32.dll`: Copy/Link/Move/NoDrop) and **File Explorer / Win32 splitter & autoscroll** cursors (`comctl32.dll`, `explorerframe.dll`) using a zero-GDI lazy-load path in non-Chromium GUI processes.

Loads Stardust Neko's native multi-DPI (32/48/64/96) SDF `.ani` frames directly without pixel-art nearest-neighbor resampling.
*/
// ==/WindhawkModReadme==

// ==WindhawkModSettings==
/*
- CursorSizeOverride: 0
  $name: 自定义光标物理像素大小 (0 = 自动跟随系统大小与 DPI)
- DisableOleAndShellCursors: false
  $name: 禁用系统 OLE 文件拖拽与资源管理器光标接管 (ole32 / comctl32 / explorerframe)
- PanCenter:
    - keepOriginal: false
      $name: 保留原版中键静止光标
    - curFile: "%LOCALAPPDATA%\\Stardust-Neko-Pointers\\v3.0-60fps\\Soft-Companion-Light\\Extended\\ext-pan-center.ani"
      $name: 自定义光标路径 (.ani/.cur 或 IDC_*)
  $name: 中键静止圆圈 (PanCenter)
- PanUp:
    - keepOriginal: false
      $name: 保留原版中键上滚光标
    - curFile: "%LOCALAPPDATA%\\Stardust-Neko-Pointers\\v3.0-60fps\\Soft-Companion-Light\\Extended\\ext-pan-up.ani"
      $name: 自定义光标路径 (.ani/.cur 或 IDC_*)
  $name: 中键向上滚动 (PanUp)
- PanDown:
    - keepOriginal: false
      $name: 保留原版中键下滚光标
    - curFile: "%LOCALAPPDATA%\\Stardust-Neko-Pointers\\v3.0-60fps\\Soft-Companion-Light\\Extended\\ext-pan-down.ani"
      $name: 自定义光标路径 (.ani/.cur 或 IDC_*)
  $name: 中键向下滚动 (PanDown)
- PanLeft:
    - keepOriginal: false
      $name: 保留原版中键左滚光标
    - curFile: "%LOCALAPPDATA%\\Stardust-Neko-Pointers\\v3.0-60fps\\Soft-Companion-Light\\Extended\\ext-pan-left.ani"
      $name: 自定义光标路径 (.ani/.cur 或 IDC_*)
  $name: 中键向左滚动 (PanLeft)
- PanRight:
    - keepOriginal: false
      $name: 保留原版中键右滚光标
    - curFile: "%LOCALAPPDATA%\\Stardust-Neko-Pointers\\v3.0-60fps\\Soft-Companion-Light\\Extended\\ext-pan-right.ani"
      $name: 自定义光标路径 (.ani/.cur 或 IDC_*)
  $name: 中键向右滚动 (PanRight)
- Grab:
    - keepOriginal: false
      $name: 保留 Chromium 原版 grab
    - curFile: "%LOCALAPPDATA%\\Stardust-Neko-Pointers\\v3.0-60fps\\Soft-Companion-Light\\Extended\\ext-grab.ani"
      $name: 自定义光标路径 (.ani/.cur 或 IDC_*)
  $name: 可拖动张开手 (grab)
- Grabbing:
    - keepOriginal: false
      $name: 保留 Chromium 原版 grabbing
    - curFile: "%LOCALAPPDATA%\\Stardust-Neko-Pointers\\v3.0-60fps\\Soft-Companion-Light\\Extended\\ext-grabbing.ani"
      $name: 自定义光标路径 (.ani/.cur 或 IDC_*)
  $name: 按住拖动握拳 (grabbing)
- ZoomIn:
    - keepOriginal: false
      $name: 保留原版 zoom-in
    - curFile: "%LOCALAPPDATA%\\Stardust-Neko-Pointers\\v3.0-60fps\\Soft-Companion-Light\\Extended\\ext-zoom-in.ani"
      $name: 自定义光标路径
  $name: 放大镜 + (zoom-in)
- ZoomOut:
    - keepOriginal: false
      $name: 保留原版 zoom-out
    - curFile: "%LOCALAPPDATA%\\Stardust-Neko-Pointers\\v3.0-60fps\\Soft-Companion-Light\\Extended\\ext-zoom-out.ani"
      $name: 自定义光标路径
  $name: 放大镜 - (zoom-out)
- Cell:
    - keepOriginal: false
      $name: 保留原版 cell
    - curFile: "%LOCALAPPDATA%\\Stardust-Neko-Pointers\\v3.0-60fps\\Soft-Companion-Light\\Extended\\ext-cell.ani"
      $name: 自定义光标路径
  $name: 单元格十字 (cell)
- VerticalText:
    - keepOriginal: false
      $name: 保留原版 vertical-text
    - curFile: "%LOCALAPPDATA%\\Stardust-Neko-Pointers\\v3.0-60fps\\Soft-Companion-Light\\Extended\\ext-vertical-text.ani"
      $name: 自定义光标路径
  $name: 竖排文本 (vertical-text)
- Alias:
    - keepOriginal: false
      $name: 保留原版 alias
    - curFile: "%LOCALAPPDATA%\\Stardust-Neko-Pointers\\v3.0-60fps\\Soft-Companion-Light\\Extended\\ext-alias.ani"
      $name: 自定义光标路径
  $name: 快捷方式箭头 (alias)
- Copy:
    - keepOriginal: false
      $name: 保留原版 copy
    - curFile: "%LOCALAPPDATA%\\Stardust-Neko-Pointers\\v3.0-60fps\\Soft-Companion-Light\\Extended\\ext-copy.ani"
      $name: 自定义光标路径
  $name: 复制箭头 (copy)
- ColResize:
    - keepOriginal: false
      $name: 保留原版 col-resize
    - curFile: "%LOCALAPPDATA%\\Stardust-Neko-Pointers\\v3.0-60fps\\Soft-Companion-Light\\Extended\\ext-col-resize.ani"
      $name: 自定义光标路径
  $name: 左右分栏拖动 (col-resize)
- RowResize:
    - keepOriginal: false
      $name: 保留原版 row-resize
    - curFile: "%LOCALAPPDATA%\\Stardust-Neko-Pointers\\v3.0-60fps\\Soft-Companion-Light\\Extended\\ext-row-resize.ani"
      $name: 自定义光标路径
  $name: 上下分栏拖动 (row-resize)
*/
// ==/WindhawkModSettings==

#include <windows.h>
#include <windhawk_utils.h>
#include <atomic>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <map>
#include <set>
#include <string>
#include <vector>

enum class CursorKind : int {
    Unknown = 0,
    Grab,
    Grabbing,
    ZoomIn,
    ZoomOut,
    Cell,
    VerticalText,
    Alias,
    Copy,
    ColResize,
    RowResize,
    PanCenter,
    PanUp,
    PanDown,
    PanLeft,
    PanRight,
    SystemArrow,
    SystemNo,
    SystemHand,
    Count
};

static const wchar_t* CursorKindName(CursorKind t) {
    switch (t) {
        case CursorKind::Grab:          return L"grab";
        case CursorKind::Grabbing:      return L"grabbing";
        case CursorKind::ZoomIn:        return L"zoom-in";
        case CursorKind::ZoomOut:       return L"zoom-out";
        case CursorKind::Cell:          return L"cell";
        case CursorKind::VerticalText:  return L"vertical-text";
        case CursorKind::Alias:         return L"alias";
        case CursorKind::Copy:          return L"copy";
        case CursorKind::ColResize:     return L"col-resize";
        case CursorKind::RowResize:     return L"row-resize";
        case CursorKind::PanCenter:     return L"pan-center";
        case CursorKind::PanUp:         return L"pan-up";
        case CursorKind::PanDown:       return L"pan-down";
        case CursorKind::PanLeft:       return L"pan-left";
        case CursorKind::PanRight:      return L"pan-right";
        case CursorKind::SystemArrow:   return L"system-arrow";
        case CursorKind::SystemNo:      return L"system-no";
        case CursorKind::SystemHand:    return L"system-hand";
        default:                        return L"unknown";
    }
}

struct ModSettings {
    HCURSOR replacement[static_cast<int>(CursorKind::Count)] = {};
};

static SRWLOCK g_lock = SRWLOCK_INIT;

struct SharedLock {
    explicit SharedLock(SRWLOCK& lock) : lock_(lock) { AcquireSRWLockShared(&lock_); }
    ~SharedLock() { ReleaseSRWLockShared(&lock_); }
    SRWLOCK& lock_;
};

struct ExclusiveLock {
    explicit ExclusiveLock(SRWLOCK& lock) : lock_(lock) { AcquireSRWLockExclusive(&lock_); }
    ~ExclusiveLock() { ReleaseSRWLockExclusive(&lock_); }
    SRWLOCK& lock_;
};

static std::set<HCURSOR> g_systemCursors;
static std::map<HCURSOR, CursorKind> g_classifiedCursors;
static std::map<HCURSOR, int> g_classifying;
static unsigned g_generation = 0;
static std::map<HCURSOR, int> g_destroying;
static ModSettings g_settings;

static thread_local bool g_inSetCursorHook = false;
struct SetCursorHookScope {
    SetCursorHookScope() { g_inSetCursorHook = true; }
    ~SetCursorHookScope() { g_inSetCursorHook = false; }
};

static std::atomic<bool> g_unloading{false};
static bool g_isChromium = false;
static std::atomic<bool> g_slotLoaded[static_cast<int>(CursorKind::Count)]{};
static std::atomic<bool> g_oleAndShellEnabled{true};
static std::map<std::wstring, HCURSOR> g_fileCursors;
static SRWLOCK g_loadLock = SRWLOCK_INIT;

using DestroyCursor_t = decltype(&DestroyCursor);
static DestroyCursor_t DestroyCursor_Original;

struct SystemCursor { const wchar_t* name; LPCWSTR id; };
static const SystemCursor kSystemCursors[] = {
    { L"IDC_ARROW",       IDC_ARROW },
    { L"IDC_IBEAM",       IDC_IBEAM },
    { L"IDC_WAIT",        IDC_WAIT },
    { L"IDC_CROSS",       IDC_CROSS },
    { L"IDC_UPARROW",     IDC_UPARROW },
    { L"IDC_SIZENWSE",    IDC_SIZENWSE },
    { L"IDC_SIZENESW",    IDC_SIZENESW },
    { L"IDC_SIZEWE",      IDC_SIZEWE },
    { L"IDC_SIZENS",      IDC_SIZENS },
    { L"IDC_SIZEALL",     IDC_SIZEALL },
    { L"IDC_NO",          IDC_NO },
    { L"IDC_HAND",        IDC_HAND },
    { L"IDC_APPSTARTING", IDC_APPSTARTING },
    { L"IDC_HELP",        IDC_HELP },
    { L"IDC_PIN",         IDC_PIN },
    { L"IDC_PERSON",      IDC_PERSON },
};

static LPCWSTR ResolveIdcConstant(const std::wstring& name) {
    for (const auto& e : kSystemCursors) {
        if (_wcsicmp(name.c_str(), e.name) == 0) {
            return e.id;
        }
    }
    return NULL;
}

static constexpr UINT kCursorCreationScalingNone = 1;
static constexpr UINT kCursorCreationScalingDefault = 2;
using SetThreadCursorCreationScaling_t = UINT (WINAPI*)(UINT);

static SetThreadCursorCreationScaling_t GetSetThreadCursorCreationScaling() {
    static SetThreadCursorCreationScaling_t fn = []() {
        HMODULE u32 = GetModuleHandleW(L"user32.dll");
        return u32 ? reinterpret_cast<SetThreadCursorCreationScaling_t>(
                         GetProcAddress(u32, "SetThreadCursorCreationScaling"))
                   : nullptr;
    }();
    return fn;
}

static uint32_t ReadLE32(const uint8_t* p) {
    return static_cast<uint32_t>(p[0]) |
           (static_cast<uint32_t>(p[1]) << 8) |
           (static_cast<uint32_t>(p[2]) << 16) |
           (static_cast<uint32_t>(p[3]) << 24);
}

static uint16_t ReadLE16(const uint8_t* p) {
    return static_cast<uint16_t>(p[0]) | (static_cast<uint16_t>(p[1]) << 8);
}

static void AppendLE16(std::vector<uint8_t>& out, uint16_t v) {
    out.push_back(static_cast<uint8_t>(v & 0xFF));
    out.push_back(static_cast<uint8_t>((v >> 8) & 0xFF));
}

static void AppendLE32(std::vector<uint8_t>& out, uint32_t v) {
    out.push_back(static_cast<uint8_t>(v & 0xFF));
    out.push_back(static_cast<uint8_t>((v >> 8) & 0xFF));
    out.push_back(static_cast<uint8_t>((v >> 16) & 0xFF));
    out.push_back(static_cast<uint8_t>((v >> 24) & 0xFF));
}

// Nearest-neighbor resize of a single 32-bit BGRA BI_RGB .CUR blob to targetPx x targetPx.
// Returns true and writes resized .CUR into dstBlob if resampled; false to keep original blob.
static bool NearestResizeCurBlob(const uint8_t* src, size_t srcLen, int targetPx,
                                 std::vector<uint8_t>& dstBlob) {
    if (srcLen < 22) return false;
    uint16_t reserved = ReadLE16(src);
    uint16_t type = ReadLE16(src + 2);
    uint16_t count = ReadLE16(src + 4);
    if (reserved != 0 || (type != 1 && type != 2) || count < 1) return false;

    // Pick first (or largest) 32-bit BI_RGB DIB entry
    size_t bestOff = 0, bestBytes = 0;
    int bestW = 0, bestH = 0, bestHx = 0, bestHy = 0;
    for (uint16_t i = 0; i < count; ++i) {
        size_t eoff = 6 + static_cast<size_t>(i) * 16;
        if (eoff + 16 > srcLen) break;
        uint16_t hx = ReadLE16(src + eoff + 4);
        uint16_t hy = ReadLE16(src + eoff + 6);
        uint32_t bytesInRes = ReadLE32(src + eoff + 8);
        uint32_t imgOff = ReadLE32(src + eoff + 12);
        if (imgOff + 40 > srcLen || bytesInRes < 40 || imgOff + bytesInRes > srcLen) continue;
        // Skip PNG-encoded frames (PNG signature 89 50 4E 47)
        if (src[imgOff] == 0x89 && src[imgOff + 1] == 0x50) continue;
        uint32_t biSize = ReadLE32(src + imgOff);
        int32_t biW = static_cast<int32_t>(ReadLE32(src + imgOff + 4));
        int32_t biH = static_cast<int32_t>(ReadLE32(src + imgOff + 8));
        uint16_t biBitCount = ReadLE16(src + imgOff + 14);
        uint32_t biComp = ReadLE32(src + imgOff + 16);
        if (biSize < 40 || biW <= 0 || biH <= 0 || (biH % 2) != 0 || biBitCount != 32 || biComp != 0) {
            continue;
        }
        int h = biH / 2;
        size_t xorSize = static_cast<size_t>(biW) * static_cast<size_t>(h) * 4;
        if (imgOff + biSize + xorSize > srcLen) continue;
        if (biW > bestW) {
            bestW = biW; bestH = h;
            bestHx = hx; bestHy = hy;
            bestOff = imgOff + biSize;
            bestBytes = bytesInRes;
        }
    }
    if (bestW <= 0 || bestH <= 0 || (bestW == targetPx && bestH == targetPx)) {
        return false;
    }

    const int dstW = targetPx;
    const int dstH = targetPx;
    const uint16_t dstHx = static_cast<uint16_t>((bestHx * dstW + bestW / 2) / bestW);
    const uint16_t dstHy = static_cast<uint16_t>((bestHy * dstH + bestH / 2) / bestH);
    const size_t dstXorSize = static_cast<size_t>(dstW) * static_cast<size_t>(dstH) * 4;
    const size_t andStride = ((static_cast<size_t>(dstW) + 31) / 32) * 4;
    const size_t dstAndSize = andStride * static_cast<size_t>(dstH);
    const size_t dibSize = 40 + dstXorSize + dstAndSize;

    dstBlob.clear();
    dstBlob.reserve(22 + dibSize);
    // ICONDIR
    AppendLE16(dstBlob, 0);
    AppendLE16(dstBlob, type);
    AppendLE16(dstBlob, 1);
    // ICONDIRENTRY
    dstBlob.push_back(dstW >= 256 ? 0 : static_cast<uint8_t>(dstW));
    dstBlob.push_back(dstH >= 256 ? 0 : static_cast<uint8_t>(dstH));
    dstBlob.push_back(0);
    dstBlob.push_back(0);
    AppendLE16(dstBlob, dstHx);
    AppendLE16(dstBlob, dstHy);
    AppendLE32(dstBlob, static_cast<uint32_t>(dibSize));
    AppendLE32(dstBlob, 22);
    // BITMAPINFOHEADER
    AppendLE32(dstBlob, 40);
    AppendLE32(dstBlob, static_cast<uint32_t>(dstW));
    AppendLE32(dstBlob, static_cast<uint32_t>(dstH * 2));
    AppendLE16(dstBlob, 1);
    AppendLE16(dstBlob, 32);
    AppendLE32(dstBlob, 0);
    AppendLE32(dstBlob, static_cast<uint32_t>(dstXorSize));
    AppendLE32(dstBlob, 0);
    AppendLE32(dstBlob, 0);
    AppendLE32(dstBlob, 0);
    AppendLE32(dstBlob, 0);

    // Bottom-up 32-bit BGRA XOR bitmap via exact integer Nearest-Neighbor sampling
    const uint8_t* srcXor = src + bestOff;
    std::vector<uint8_t> andMask(dstAndSize, 0);
    for (int y = 0; y < dstH; ++y) {
        int sy = (y * bestH) / dstH;
        const uint8_t* srcRow = srcXor + static_cast<size_t>(sy) * static_cast<size_t>(bestW) * 4;
        uint8_t* andRow = andMask.data() + static_cast<size_t>(y) * andStride;
        for (int x = 0; x < dstW; ++x) {
            int sx = (x * bestW) / dstW;
            const uint8_t* sp = srcRow + static_cast<size_t>(sx) * 4;
            dstBlob.push_back(sp[0]);
            dstBlob.push_back(sp[1]);
            dstBlob.push_back(sp[2]);
            dstBlob.push_back(sp[3]);
            if (sp[3] == 0) {
                andRow[x >> 3] |= static_cast<uint8_t>(1u << (7 - (x & 7)));
            }
        }
    }
    dstBlob.insert(dstBlob.end(), andMask.begin(), andMask.end());
    return true;
}

// Builds a cached native targetPx x targetPx .ani/.cur file using crisp Nearest-Neighbor scaling
// so Win11 LoadImageW(targetPx, targetPx) under CURSOR_CREATION_SCALING_NONE performs zero
// bilinear/halftone filtering.
static std::wstring PrepareNearestCachedCursorFile(const std::wstring& source, int targetPx) {
    WIN32_FILE_ATTRIBUTE_DATA fad = {};
    if (!GetFileAttributesExW(source.c_str(), GetFileExInfoStandard, &fad)) {
        return source;
    }

    // Build deterministic cache key from path + size + mtime + targetPx
    uint64_t h = 14695981039346656037ULL;
    auto mix = [&](const void* data, size_t n) {
        const uint8_t* p = static_cast<const uint8_t*>(data);
        for (size_t i = 0; i < n; ++i) {
            h ^= p[i];
            h *= 1099511628211ULL;
        }
    };
    mix(source.data(), source.size() * sizeof(wchar_t));
    mix(&fad.nFileSizeLow, sizeof(fad.nFileSizeLow));
    mix(&fad.nFileSizeHigh, sizeof(fad.nFileSizeHigh));
    mix(&fad.ftLastWriteTime, sizeof(fad.ftLastWriteTime));
    mix(&targetPx, sizeof(targetPx));

    wchar_t tempDir[MAX_PATH] = {};
    DWORD tlen = GetTempPathW(MAX_PATH, tempDir);
    if (tlen == 0 || tlen >= MAX_PATH - 64) {
        return source;
    }
    std::wstring cacheDir = std::wstring(tempDir) + L"gemini_wh_nn_v1";
    CreateDirectoryW(cacheDir.c_str(), NULL);

    std::wstring ext = L".ani";
    size_t dot = source.rfind(L'.');
    if (dot != std::wstring::npos && source.size() - dot <= 6) {
        ext = source.substr(dot);
    }
    wchar_t nameBuf[96];
    wsprintfW(nameBuf, L"%08X%08X_%d%s",
              static_cast<unsigned>(h >> 32), static_cast<unsigned>(h & 0xFFFFFFFFu),
              targetPx, ext.c_str());
    std::wstring cachePath = cacheDir + L"\\" + nameBuf;

    DWORD attr = GetFileAttributesW(cachePath.c_str());
    if (attr != INVALID_FILE_ATTRIBUTES && !(attr & FILE_ATTRIBUTE_DIRECTORY)) {
        return cachePath;
    }

    // Read source file
    HANDLE hf = CreateFileW(source.c_str(), GENERIC_READ,
                            FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                            NULL, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, NULL);
    if (hf == INVALID_HANDLE_VALUE) return source;
    DWORD fsize = GetFileSize(hf, NULL);
    if (fsize == INVALID_FILE_SIZE || fsize < 22 || fsize > 16 * 1024 * 1024) {
        CloseHandle(hf);
        return source;
    }
    std::vector<uint8_t> buf(fsize);
    DWORD rd = 0;
    bool okRead = ReadFile(hf, buf.data(), fsize, &rd, NULL) && rd == fsize;
    CloseHandle(hf);
    if (!okRead) return source;

    std::vector<uint8_t> outFile;
    bool modified = false;

    if (buf.size() >= 12 && memcmp(buf.data(), "RIFF", 4) == 0 && memcmp(buf.data() + 8, "ACON", 4) == 0) {
        // Rebuild RIFF ACON preserving all chunks, nearest-resampling each 'icon' inside LIST 'fram'
        std::vector<uint8_t> aconBody;
        aconBody.insert(aconBody.end(), {'A', 'C', 'O', 'N'});
        size_t pos = 12;
        while (pos + 8 <= buf.size()) {
            const uint8_t* chId = buf.data() + pos;
            uint32_t chSize = ReadLE32(buf.data() + pos + 4);
            pos += 8;
            if (pos + chSize > buf.size()) break;

            if (memcmp(chId, "LIST", 4) == 0 && chSize >= 4 && memcmp(buf.data() + pos, "fram", 4) == 0) {
                std::vector<uint8_t> framBody;
                framBody.insert(framBody.end(), {'f', 'r', 'a', 'm'});
                size_t fpos = pos + 4;
                size_t fend = pos + chSize;
                while (fpos + 8 <= fend) {
                    const uint8_t* subId = buf.data() + fpos;
                    uint32_t subSize = ReadLE32(buf.data() + fpos + 4);
                    fpos += 8;
                    if (fpos + subSize > fend) break;

                    const uint8_t* payload = buf.data() + fpos;
                    size_t payloadLen = subSize;
                    std::vector<uint8_t> resampled;
                    if (memcmp(subId, "icon", 4) == 0 &&
                        NearestResizeCurBlob(payload, payloadLen, targetPx, resampled)) {
                        payload = resampled.data();
                        payloadLen = resampled.size();
                        modified = true;
                    }
                    framBody.insert(framBody.end(), subId, subId + 4);
                    AppendLE32(framBody, static_cast<uint32_t>(payloadLen));
                    framBody.insert(framBody.end(), payload, payload + payloadLen);
                    if (payloadLen & 1) framBody.push_back(0);

                    fpos += subSize + (subSize & 1);
                }
                aconBody.insert(aconBody.end(), {'L', 'I', 'S', 'T'});
                AppendLE32(aconBody, static_cast<uint32_t>(framBody.size()));
                aconBody.insert(aconBody.end(), framBody.begin(), framBody.end());
                if (framBody.size() & 1) aconBody.push_back(0);
            } else {
                aconBody.insert(aconBody.end(), chId, chId + 4);
                AppendLE32(aconBody, chSize);
                aconBody.insert(aconBody.end(), buf.data() + pos, buf.data() + pos + chSize);
                if (chSize & 1) aconBody.push_back(0);
            }
            pos += chSize + (chSize & 1);
        }
        if (modified) {
            outFile.reserve(8 + aconBody.size());
            outFile.insert(outFile.end(), {'R', 'I', 'F', 'F'});
            AppendLE32(outFile, static_cast<uint32_t>(aconBody.size()));
            outFile.insert(outFile.end(), aconBody.begin(), aconBody.end());
        }
    } else {
        // Single .cur file
        modified = NearestResizeCurBlob(buf.data(), buf.size(), targetPx, outFile);
    }

    if (!modified || outFile.empty()) {
        return source;
    }

    // Atomic process/thread-safe write via unique temp file
    std::wstring tmpPath = cachePath + L"." + std::to_wstring(GetCurrentProcessId()) +
                           L"." + std::to_wstring(GetCurrentThreadId()) + L".tmp";
    HANDLE hw = CreateFileW(tmpPath.c_str(), GENERIC_WRITE, 0, NULL, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
    if (hw == INVALID_HANDLE_VALUE) return source;
    DWORD wr = 0;
    bool okWrite = WriteFile(hw, outFile.data(), static_cast<DWORD>(outFile.size()), &wr, NULL) &&
                   wr == outFile.size();
    CloseHandle(hw);
    if (!okWrite) {
        DeleteFileW(tmpPath.c_str());
        return source;
    }
    if (!MoveFileExW(tmpPath.c_str(), cachePath.c_str(), 0)) {
        // Another process already published the identical cache file
        DeleteFileW(tmpPath.c_str());
        if (GetFileAttributesW(cachePath.c_str()) == INVALID_FILE_ATTRIBUTES) {
            return source;
        }
    }
    return cachePath;
}

static std::wstring ExpandEnvPath(const std::wstring& raw) {
    if (raw.find(L'%') == std::wstring::npos) {
        return raw;
    }
    DWORD needed = ExpandEnvironmentStringsW(raw.c_str(), nullptr, 0);
    if (needed == 0 || needed > 32768) {
        return raw;
    }
    std::wstring expanded(needed, L'\0');
    DWORD written = ExpandEnvironmentStringsW(raw.c_str(), expanded.data(), needed);
    if (written == 0 || written > needed) {
        return raw;
    }
    if (!expanded.empty() && expanded.back() == L'\0') {
        expanded.pop_back();
    }
    return expanded;
}

static HCURSOR LoadCursorFromSource(const std::wstring& rawSource) {
    std::wstring source = ExpandEnvPath(rawSource);
    if (source.empty()) {
        return NULL;
    }

    LPCWSTR idcId = ResolveIdcConstant(source);
    if (idcId) {
        HCURSOR h = LoadCursorW(NULL, idcId);
        if (!h) {
            Wh_Log(L"Cannot load IDC cursor '%s' (err=%lu)", source.c_str(), GetLastError());
        }
        return h;
    }

    // CursorBaseSize is a user preference, not a physical bitmap width. In auto
    // mode let Windows select the resource and scale it for the active monitor.
    const int requested = Wh_GetIntSetting(L"CursorSizeOverride");
    const int targetPx = (requested >= 16 && requested <= 256) ? requested : 0;
    const std::wstring cacheKey = source + L"#" + std::to_wstring(targetPx);
    auto cached = g_fileCursors.find(cacheKey);
    if (cached != g_fileCursors.end()) {
        return cached->second;
    }

    const auto setScaling = GetSetThreadCursorCreationScaling();
    const UINT mode = targetPx ? kCursorCreationScalingNone : kCursorCreationScalingDefault;
    const UINT prevScaling = setScaling ? setScaling(mode) : 0;
    HCURSOR h = static_cast<HCURSOR>(LoadImageW(
        NULL, source.c_str(), IMAGE_CURSOR, targetPx, targetPx,
        LR_LOADFROMFILE | (targetPx ? 0 : LR_DEFAULTSIZE)));
    const DWORD error = h ? ERROR_SUCCESS : GetLastError();
    if (setScaling && prevScaling != 0) {
        setScaling(prevScaling);
    }
    if (h) {
        g_fileCursors[cacheKey] = h;
        Wh_Log(L"Loaded '%s' (overridePx=%d) -> %p", source.c_str(), targetPx, h);
        return h;
    }

    Wh_Log(L"Cannot load file cursor '%s' (err=%lu)", source.c_str(), error);
    return NULL;
}

struct CursorFingerprint {
    int canvasW = 0, canvasH = 0;
    int hotspotX = 0, hotspotY = 0;
    uint32_t pixelHashZero = 0;     // FNV-1a drawn over 0x00000000 (matches Chromium CSS table)
    uint32_t pixelHashMagenta = 0;  // FNV-1a drawn over 0xFFFF00FF (lossless for mono/XOR pan cursors)
};

static bool ComputeFingerprint(HCURSOR hCursor, CursorFingerprint& fp) {
    ICONINFO ii = {};
    if (!GetIconInfo(hCursor, &ii)) {
        return false;
    }
    fp.hotspotX = static_cast<int>(ii.xHotspot);
    fp.hotspotY = static_cast<int>(ii.yHotspot);

    HBITMAP hbm = ii.hbmColor ? ii.hbmColor : ii.hbmMask;
    if (hbm) {
        BITMAP bm = {};
        if (GetObject(hbm, sizeof(bm), &bm)) {
            fp.canvasW = bm.bmWidth;
            fp.canvasH = bm.bmHeight;
            if (!ii.hbmColor) fp.canvasH /= 2;
        }
    }
    if (ii.hbmColor) DeleteObject(ii.hbmColor);
    if (ii.hbmMask)  DeleteObject(ii.hbmMask);

    if (fp.canvasW <= 0 || fp.canvasH <= 0) return false;

    HDC hdcScreen = GetDC(NULL);
    if (!hdcScreen) return false;
    HDC hdcMem = CreateCompatibleDC(hdcScreen);
    if (!hdcMem) { ReleaseDC(NULL, hdcScreen); return false; }

    BITMAPINFO bmi = {};
    bmi.bmiHeader.biSize = sizeof(BITMAPINFOHEADER);
    bmi.bmiHeader.biWidth = fp.canvasW;
    bmi.bmiHeader.biHeight = -fp.canvasH;
    bmi.bmiHeader.biPlanes = 1;
    bmi.bmiHeader.biBitCount = 32;
    bmi.bmiHeader.biCompression = BI_RGB;

    void* pBits = nullptr;
    HBITMAP hDib = CreateDIBSection(hdcMem, &bmi, DIB_RGB_COLORS, &pBits, NULL, 0);
    if (!hDib || !pBits) {
        if (hDib) DeleteObject(hDib);
        DeleteDC(hdcMem); ReleaseDC(NULL, hdcScreen); return false;
    }

    HGDIOBJ hOld = SelectObject(hdcMem, hDib);
    int pixelCount = fp.canvasW * fp.canvasH;
    int dataSize = pixelCount * 4;

    // Pass 1: Zero background (for exact Chromium CSS hashes)
    memset(pBits, 0, dataSize);
    if (!DrawIconEx(hdcMem, 0, 0, hCursor, fp.canvasW, fp.canvasH, 0, NULL, DI_NORMAL)) {
        SelectObject(hdcMem, hOld);
        DeleteObject(hDib); DeleteDC(hdcMem); ReleaseDC(NULL, hdcScreen);
        return false;
    }
    GdiFlush();
    BYTE* px = static_cast<BYTE*>(pBits);
    uint32_t h0 = 0x811c9dc5u;
    for (int i = 0; i < dataSize; i++) {
        h0 ^= px[i];
        h0 *= 0x01000193u;
    }
    fp.pixelHashZero = h0;

    // Pass 2: Magenta background (distinguishes transparent / black / white / XOR)
    uint32_t* px32 = static_cast<uint32_t*>(pBits);
    for (int i = 0; i < pixelCount; i++) {
        px32[i] = 0xFFFF00FFu;
    }
    if (DrawIconEx(hdcMem, 0, 0, hCursor, fp.canvasW, fp.canvasH, 0, NULL, DI_NORMAL)) {
        GdiFlush();
        uint32_t hm = 0x811c9dc5u;
        for (int i = 0; i < dataSize; i++) {
            hm ^= px[i];
            hm *= 0x01000193u;
        }
        fp.pixelHashMagenta = hm;
    }

    SelectObject(hdcMem, hOld);
    DeleteObject(hDib);
    DeleteDC(hdcMem);
    ReleaseDC(NULL, hdcScreen);
    return true;
}

static const int kCanonicalCursorSize = 32;

struct KnownCursor {
    uint32_t hash;
    int hotspotX, hotspotY;
    CursorKind type;
};

static const KnownCursor kChromiumCursors[] = {
    // 10 Chromium hardcoded CSS cursors
    {0x860C8213, 13, 13, CursorKind::Grab},          // IDC_HAND_GRAB
    {0x4362F14D, 13, 13, CursorKind::Grabbing},      // IDC_HAND_GRABBING
    {0xB04E9BA5, 6, 6, CursorKind::ZoomIn},          // IDC_ZOOMIN
    {0xB9D3DBA5, 6, 6, CursorKind::ZoomOut},         // IDC_ZOOMOUT
    {0x728A3F45, 7, 7, CursorKind::Cell},            // IDC_CELL
    {0x4D9DBAE5, 9, 3, CursorKind::VerticalText},    // IDC_VERTICALTEXT
    {0x7CA4E2C5, 7, 4, CursorKind::Alias},           // IDC_ALIAS
    {0x705F6A0C, 7, 4, CursorKind::Copy},            // IDC_COPYCUR
    {0xAD2C0B45, 10, 8, CursorKind::ColResize},      // IDC_COLRESIZE
    {0x25B107C5, 9, 10, CursorKind::RowResize},      // IDC_ROWRESIZE
    // 11 Chromium bundled middle-click autoscroll cursors (verified across Antigravity / Quark / Chrome / Edge)
    {0x5312DC69, 16, 16, CursorKind::PanCenter},     // IDC_PAN_MIDDLE (both axes)
    {0x4AF74B07, 16, 16, CursorKind::PanCenter},     // IDC_PAN_MIDDLE_HORIZONTAL
    {0xD8504480, 16, 16, CursorKind::PanCenter},     // IDC_PAN_MIDDLE_VERTICAL
    {0x81874C5D, 16, 16, CursorKind::PanUp},         // IDC_PAN_NORTH
    {0xEAEA444A, 16, 16, CursorKind::PanUp},         // IDC_PAN_NORTH_EAST
    {0xD20DED69, 16, 16, CursorKind::PanUp},         // IDC_PAN_NORTH_WEST
    {0x26198583, 16, 16, CursorKind::PanDown},       // IDC_PAN_SOUTH
    {0x40A6B409, 16, 16, CursorKind::PanDown},       // IDC_PAN_SOUTH_EAST
    {0x7F17DA61, 16, 16, CursorKind::PanDown},       // IDC_PAN_SOUTH_WEST
    {0xA1378A40, 16, 16, CursorKind::PanRight},      // IDC_PAN_EAST
    {0x9DEE04D3, 16, 16, CursorKind::PanLeft},       // IDC_PAN_WEST
};

// Built dynamically at init from user32.dll resources 32652..32662 so it matches
// Chromium's bundled copies of Windows autoscroll cursors on this OS build.
static std::vector<KnownCursor> g_panRefCursors;

static CursorKind MapAutoscrollId(WORD resId) {
    switch (resId) {
        case 32652: // Vertical autoscroll origin
        case 32653: // Horizontal autoscroll origin
        case 32654: // Both-axes autoscroll origin
            return CursorKind::PanCenter;
        case 32655: // North
        case 32659: // Northwest
        case 32660: // Northeast
            return CursorKind::PanUp;
        case 32656: // South
        case 32661: // Southwest
        case 32662: // Southeast
            return CursorKind::PanDown;
        case 32657: // West
            return CursorKind::PanLeft;
        case 32658: // East
            return CursorKind::PanRight;
        default:
            return CursorKind::Unknown;
    }
}

static void InitAutoscrollReferences() {
    g_panRefCursors.clear();
    for (WORD id = 32652; id <= 32662; ++id) {
        CursorKind kind = MapAutoscrollId(id);
        if (kind == CursorKind::Unknown) continue;
        HCURSOR h = static_cast<HCURSOR>(LoadImageW(
            NULL, MAKEINTRESOURCEW(id), IMAGE_CURSOR,
            kCanonicalCursorSize, kCanonicalCursorSize, 0));
        if (!h) continue;
        CursorFingerprint fp = {};
        bool ok = ComputeFingerprint(h, fp);
        DestroyCursor(h);
        if (ok && fp.canvasW == kCanonicalCursorSize && fp.canvasH == kCanonicalCursorSize) {
            g_panRefCursors.push_back({fp.pixelHashMagenta, fp.hotspotX, fp.hotspotY, kind});
            Wh_Log(L"Autoscroll ref #%u -> %s (mhash=0x%08X hs=%d,%d)",
                   id, CursorKindName(kind), fp.pixelHashMagenta, fp.hotspotX, fp.hotspotY);
        }
    }
}

static const wchar_t* GetModuleBaseName(const wchar_t* modName) {
    if (!modName || !modName[0]) return L"";
    const wchar_t* slash = wcsrchr(modName, L'\\');
    const wchar_t* fslash = wcsrchr(modName, L'/');
    const wchar_t* base = modName;
    if (slash && slash + 1 > base) base = slash + 1;
    if (fslash && fslash + 1 > base) base = fslash + 1;
    return base;
}

static CursorKind MapSystemModuleCursor(const wchar_t* baseName, WORD resId, bool allowOleAndShell) {
    if (!baseName || !baseName[0] || resId == 0) {
        return CursorKind::Unknown;
    }
    if (_wcsicmp(baseName, L"user32.dll") == 0 || _wcsicmp(baseName, L"user32") == 0) {
        if (resId >= 32652 && resId <= 32662) {
            return MapAutoscrollId(resId);
        }
        return CursorKind::Unknown;
    }
    if (!allowOleAndShell) {
        return CursorKind::Unknown;
    }
    if (_wcsicmp(baseName, L"ole32.dll") == 0 || _wcsicmp(baseName, L"ole32") == 0) {
        switch (resId) {
            case 1: return CursorKind::SystemNo;     // NoDrop
            case 2:                                  // Move
            case 5: return CursorKind::SystemArrow;  // ScrollMove
            case 3:                                  // Copy
            case 6: return CursorKind::Copy;         // ScrollCopy
            case 4:                                  // Link
            case 7: return CursorKind::Alias;        // ScrollLink
            default: return CursorKind::Unknown;
        }
    }
    if (_wcsicmp(baseName, L"comctl32.dll") == 0 || _wcsicmp(baseName, L"comctl32") == 0) {
        switch (resId) {
            case 102: return CursorKind::Grabbing;    // Drag box + hand
            case 104: return CursorKind::Copy;        // Drag copy arrow + '+'
            case 105: return CursorKind::SystemArrow; // Drag move arrow
            case 106:                                 // Column divider <-|->
            case 107: return CursorKind::ColResize;   // Column divider <-||->
            case 108: return CursorKind::SystemHand;  // Legacy Win32 link hand
            case 109:                                 // Autoscroll origin V
            case 110:                                 // Autoscroll origin H
            case 111: return CursorKind::PanCenter;   // Autoscroll origin Both
            case 112:                                 // Autoscroll Up
            case 116:                                 // Autoscroll NE
            case 117: return CursorKind::PanUp;       // Autoscroll NW
            case 113:                                 // Autoscroll Down
            case 118:                                 // Autoscroll SE
            case 119: return CursorKind::PanDown;     // Autoscroll SW
            case 114: return CursorKind::PanRight;    // Autoscroll Right
            case 115: return CursorKind::PanLeft;     // Autoscroll Left
            case 135: return CursorKind::RowResize;   // Row divider
            default: return CursorKind::Unknown;
        }
    }
    if (_wcsicmp(baseName, L"explorerframe.dll") == 0 || _wcsicmp(baseName, L"explorerframe") == 0) {
        switch (resId) {
            case 103: return CursorKind::SystemNo;    // Hand + forbidden circle
            case 512: return CursorKind::ColResize;   // Vertical pane/column splitter <-|->
            default: return CursorKind::Unknown;
        }
    }
    return CursorKind::Unknown;
}

static CursorKind ClassifyAutoscrollFingerprint(const CursorFingerprint& fp) {
    if (fp.canvasW != kCanonicalCursorSize || fp.canvasH != kCanonicalCursorSize) {
        return CursorKind::Unknown;
    }
    // Chromium's current bundled panning artwork differs from Windows' stock cursors.
    static constexpr KnownCursor kBundledPanCursors[] = {
        {0xF8FF535D, 16, 16, CursorKind::PanRight},  // East
        {0xCAECBC0C, 16, 16, CursorKind::PanCenter}, // Middle
        {0x3A8CA954, 16, 16, CursorKind::PanCenter}, // Middle horizontal
        {0x7B00078C, 16, 16, CursorKind::PanCenter}, // Middle vertical
        {0x9F53EE0A, 16, 16, CursorKind::PanUp},     // North
        {0x1E18A74C, 16, 16, CursorKind::PanUp},     // Northeast
        {0xE47D9568, 16, 16, CursorKind::PanUp},     // Northwest
        {0x938FF2B1, 16, 16, CursorKind::PanDown},   // South
        {0x2B27B049, 16, 16, CursorKind::PanDown},   // Southeast
        {0xD666C936, 16, 16, CursorKind::PanDown},   // Southwest
        {0xBE9AFB5A, 16, 16, CursorKind::PanLeft},   // West
    };
    for (const auto& ref : kBundledPanCursors) {
        if (ref.hash == fp.pixelHashMagenta && ref.hotspotX == fp.hotspotX && ref.hotspotY == fp.hotspotY) {
            return ref.type;
        }
    }
    for (const auto& ref : g_panRefCursors) {
        if (ref.hash == fp.pixelHashMagenta &&
            std::abs(ref.hotspotX - fp.hotspotX) <= 2 &&
            std::abs(ref.hotspotY - fp.hotspotY) <= 2) {
            return ref.type;
        }
    }
    return CursorKind::Unknown;
}

static CursorKind ClassifyResourceCursor(HMODULE module, LPCWSTR name, uint32_t& hash) {
    HCURSOR canonical = static_cast<HCURSOR>(LoadImageW(
        module, name, IMAGE_CURSOR, kCanonicalCursorSize, kCanonicalCursorSize, 0));
    if (!canonical) {
        return CursorKind::Unknown;
    }
    CursorFingerprint fp = {};
    bool fingerprinted = ComputeFingerprint(canonical, fp);
    (DestroyCursor_Original ? DestroyCursor_Original : DestroyCursor)(canonical);
    if (!fingerprinted) {
        return CursorKind::Unknown;
    }

    hash = fp.pixelHashZero;
    if (fp.canvasW != kCanonicalCursorSize || fp.canvasH != kCanonicalCursorSize) {
        return CursorKind::Unknown;
    }
    for (const auto& known : kChromiumCursors) {
        if (known.hash == fp.pixelHashZero && known.hotspotX == fp.hotspotX &&
            known.hotspotY == fp.hotspotY) {
            return known.type;
        }
    }
    const auto pan = ClassifyAutoscrollFingerprint(fp);
    if (pan != CursorKind::Unknown) hash = fp.pixelHashMagenta;
    return pan;
}

static CursorKind ClassifyCursor(HCURSOR hCursor, bool allowPixelHash) {
    ICONINFOEXW info = {sizeof(info)};
    if (!GetIconInfoExW(hCursor, &info)) {
        return CursorKind::Unknown;
    }
    if (info.hbmColor) DeleteObject(info.hbmColor);
    if (info.hbmMask) DeleteObject(info.hbmMask);

    if (info.szModName[0] && info.wResID) {
        const wchar_t* baseName = GetModuleBaseName(info.szModName);
        CursorKind sysKind = MapSystemModuleCursor(
            baseName, info.wResID, g_oleAndShellEnabled.load(std::memory_order_relaxed));
        if (sysKind != CursorKind::Unknown) {
            Wh_Log(L"cursor %p: %s #%u -> %s", hCursor, baseName, info.wResID,
                   CursorKindName(sysKind));
            return sysKind;
        }
    }

    if (allowPixelHash && info.szModName[0] && (info.wResID || info.szResName[0])) {
        HMODULE module = GetModuleHandleW(info.szModName);
        CursorKind type = CursorKind::Unknown;
        uint32_t hash = 0;
        if (module) {
            type = ClassifyResourceCursor(
                module, info.wResID ? MAKEINTRESOURCEW(info.wResID) : info.szResName, hash);
        }
        if (type == CursorKind::Unknown && !module) {
            // A resource-only module can leave an opaque identifier, not a DLL path.
            // Match the exact panning artwork on the live handle in that case.
            CursorFingerprint fp{};
            if (ComputeFingerprint(hCursor, fp)) {
                type = ClassifyAutoscrollFingerprint(fp);
                hash = fp.pixelHashMagenta;
            }
        }
        std::wstring resource = info.wResID ? L"#" + std::to_wstring(info.wResID)
                                            : std::wstring(info.szResName);
        Wh_Log(L"cursor %p: %s %s hash=0x%08X -> %s", hCursor, info.szModName,
               resource.c_str(), hash, CursorKindName(type));
        return type;
    }
    return CursorKind::Unknown;
}

static const char* kChromiumExeExports[] = {
    "GetHandleVerifier",
    "IsSandboxedProcess",
};

static BOOL CALLBACK StopAtFirstResource(HMODULE, LPCWSTR, LPWSTR, LONG_PTR found) {
    *(bool*)found = true;
    return FALSE;
}

static bool HasChromiumExeMarkers(HMODULE exe) {
    for (const auto* name : kChromiumExeExports) {
        if (!GetProcAddress(exe, name)) return false;
    }

    bool hasCursors = false;
    EnumResourceNamesW(exe, RT_GROUP_CURSOR, StopAtFirstResource, (LONG_PTR)&hasCursors);
    if (hasCursors) return true;

    BYTE* base = (BYTE*)exe;
    auto dos = (IMAGE_DOS_HEADER*)base;
    if (dos->e_magic != IMAGE_DOS_SIGNATURE || dos->e_lfanew <= 0 || dos->e_lfanew >= 0x10000000) {
        return false;
    }
    auto nt = (IMAGE_NT_HEADERS*)(base + dos->e_lfanew);
    if (nt->Signature != IMAGE_NT_SIGNATURE ||
        nt->OptionalHeader.Magic != IMAGE_NT_OPTIONAL_HDR_MAGIC ||
        nt->OptionalHeader.NumberOfRvaAndSizes <= IMAGE_DIRECTORY_ENTRY_IMPORT ||
        nt->FileHeader.SizeOfOptionalHeader <
            offsetof(IMAGE_OPTIONAL_HEADER, DataDirectory) +
                (IMAGE_DIRECTORY_ENTRY_IMPORT + 1) * sizeof(IMAGE_DATA_DIRECTORY)) {
        return false;
    }
    const DWORD imageSize = nt->OptionalHeader.SizeOfImage;
    const DWORD headersSize = nt->OptionalHeader.SizeOfHeaders;
    auto sections = IMAGE_FIRST_SECTION(nt);
    const WORD sectionCount = nt->FileHeader.NumberOfSections;
    if (headersSize > imageSize ||
        (DWORD)dos->e_lfanew + sizeof(IMAGE_NT_HEADERS) > headersSize ||
        (size_t)((BYTE*)(sections + sectionCount) - base) > headersSize) {
        return false;
    }

    auto readableAt = [&](DWORD rva) -> DWORD {
        for (WORD i = 0; i < sectionCount; i++) {
            const auto& s = sections[i];
            DWORD size = s.Misc.VirtualSize ? s.Misc.VirtualSize : s.SizeOfRawData;
            if ((s.Characteristics & IMAGE_SCN_MEM_READ) && rva >= s.VirtualAddress &&
                rva - s.VirtualAddress < size && size <= imageSize &&
                s.VirtualAddress <= imageSize - size) {
                return size - (rva - s.VirtualAddress);
            }
        }
        return 0;
    };

    const auto& dir = nt->OptionalHeader.DataDirectory[IMAGE_DIRECTORY_ENTRY_IMPORT];
    const DWORD count = dir.Size / sizeof(IMAGE_IMPORT_DESCRIPTOR);
    if (!dir.VirtualAddress || !count ||
        readableAt(dir.VirtualAddress) < count * sizeof(IMAGE_IMPORT_DESCRIPTOR)) {
        return false;
    }
    auto descriptors = (IMAGE_IMPORT_DESCRIPTOR*)(base + dir.VirtualAddress);
    for (DWORD i = 0; i < count; i++) {
        const auto& d = descriptors[i];
        if (!d.Name || !d.FirstThunk) break;
        DWORD available = readableAt(d.Name);
        if (!available) return false;
        const char* dll = (const char*)(base + d.Name);
        size_t len = strnlen(dll, available);
        if (len == available) return false;
        if (len > 8 && _strnicmp(dll + len - 8, "_elf.dll", 8) == 0) return true;
    }
    return false;
}

static bool IsChromiumProcess() {
    if (HasChromiumExeMarkers(GetModuleHandleW(NULL))) {
        return true;
    }
    return GetModuleHandleW(L"libcef.dll") != NULL;
}

static bool IsChromiumWhitespace(wchar_t c) {
    return (c >= 0x09 && c <= 0x0D) || c == 0x20 || c == 0x85 ||
           c == 0xA0 || c == 0x1680 || (c >= 0x2000 && c <= 0x200A) ||
           c == 0x2028 || c == 0x2029 || c == 0x202F || c == 0x205F ||
           c == 0x3000;
}

static std::wstring TrimChromiumWhitespace(const wchar_t* s) {
    const wchar_t* end = s + wcslen(s);
    while (s < end && IsChromiumWhitespace(*s)) s++;
    while (end > s && IsChromiumWhitespace(end[-1])) end--;
    return std::wstring(s, end);
}

static bool HasChromiumTypeSwitch(const wchar_t* commandLine) {
    std::wstring line = TrimChromiumWhitespace(commandLine);
    if (line.empty()) return false;

    std::wstring folded;
    for (wchar_t c : line) {
        if (c == L'"') continue;
        folded += (c >= L'A' && c <= L'Z') ? (wchar_t)(c - L'A' + L'a') : c;
    }
    if (folded.find(L"type=") == std::wstring::npos) return false;

    HMODULE shell32 = LoadLibraryW(L"shell32.dll");
    using CommandLineToArgvW_t = LPWSTR* (WINAPI*)(LPCWSTR, int*);
    auto commandLineToArgv = shell32 ? (CommandLineToArgvW_t)GetProcAddress(
                                           shell32, "CommandLineToArgvW")
                                     : nullptr;
    int argc = 0;
    LPWSTR* argv = commandLineToArgv ? commandLineToArgv(line.c_str(), &argc) : nullptr;
    if (!argv) {
        if (shell32) FreeLibrary(shell32);
        return true;
    }

    bool isChild = false;
    for (int i = 1; i < argc; i++) {
        std::wstring arg = TrimChromiumWhitespace(argv[i]);
        if (arg == L"--") break;

        size_t prefix = (arg.compare(0, 2, L"--") == 0) ? 2
                      : (!arg.empty() && (arg[0] == L'-' || arg[0] == L'/')) ? 1
                      : 0;
        if (prefix == 0 || prefix == arg.size()) continue;

        size_t eq = arg.find(L'=');
        std::wstring name = arg.substr(prefix, eq == std::wstring::npos
                                                   ? std::wstring::npos
                                                   : eq - prefix);
        if (name == L"single-argument") break;

        for (auto& c : name) {
            if (c >= L'A' && c <= L'Z') c = c - L'A' + L'a';
        }
        if (name == L"type") {
            isChild = eq != std::wstring::npos && eq + 1 < arg.size();
        }
    }
    LocalFree(argv);
    FreeLibrary(shell32);
    return isChild;
}

static bool IsElectronRunAsNode() {
    wchar_t buf[16] = {};
    DWORD n = GetEnvironmentVariableW(L"ELECTRON_RUN_AS_NODE", buf, 16);
    if (n == 0) return false;
    if (n == 1 && buf[0] == L'0') return false;
    return true;
}

static bool IsChromiumChildProcess() {
    return IsElectronRunAsNode() || HasChromiumTypeSwitch(GetCommandLineW());
}

static bool IsExcludedNonChromiumProcess() {
    wchar_t path[MAX_PATH] = {};
    DWORD len = GetModuleFileNameW(NULL, path, MAX_PATH);
    if (len == 0 || len >= MAX_PATH) {
        return true;
    }
    const wchar_t* exe = GetModuleBaseName(path);
    static const wchar_t* kExcluded[] = {
        L"windhawk.exe",
        L"windhawk-ui.exe",
        L"csrss.exe",
        L"dwm.exe",
        L"winlogon.exe",
        L"logonui.exe",
        L"lsass.exe",
        L"services.exe",
        L"smss.exe",
        L"wininit.exe",
        L"svchost.exe",
        L"fontdrvhost.exe",
        L"sihost.exe",
        L"ctfmon.exe",
        L"conhost.exe",
        L"openconsole.exe",
        L"cmd.exe",
        L"powershell.exe",
        L"pwsh.exe",
        L"runtimebroker.exe",
        L"searchindexer.exe",
        L"msmpeng.exe",
        L"wmiprvse.exe",
        L"audiodg.exe",
        L"spoolsv.exe",
        L"taskhostw.exe",
        L"dllhost.exe",
    };
    for (const auto* name : kExcluded) {
        if (_wcsicmp(exe, name) == 0) {
            return true;
        }
    }
    return false;
}

static bool IsSystemCursor(HCURSOR h) {
    return g_systemCursors.count(h) > 0;
}

static void CacheSystemCursors() {
    g_systemCursors.clear();
    for (const auto& e : kSystemCursors) {
        HCURSOR h = LoadCursorW(NULL, e.id);
        if (h) g_systemCursors.insert(h);
    }
}

static const wchar_t kKeepOriginalKey[] = L"keepOriginal";

struct TypeSetting {
    CursorKind type;
    const wchar_t* section;
    const wchar_t* defaultSource;
    LPCWSTR fallbackIdc;
};

static const TypeSetting kTypes[] = {
    {CursorKind::PanCenter,     L"PanCenter",     L"%LOCALAPPDATA%\\Stardust-Neko-Pointers\\v3.0-60fps\\Soft-Companion-Light\\Extended\\ext-pan-center.ani",    IDC_SIZEALL},
    {CursorKind::PanUp,         L"PanUp",         L"%LOCALAPPDATA%\\Stardust-Neko-Pointers\\v3.0-60fps\\Soft-Companion-Light\\Extended\\ext-pan-up.ani",        IDC_SIZENS},
    {CursorKind::PanDown,       L"PanDown",       L"%LOCALAPPDATA%\\Stardust-Neko-Pointers\\v3.0-60fps\\Soft-Companion-Light\\Extended\\ext-pan-down.ani",      IDC_SIZENS},
    {CursorKind::PanLeft,       L"PanLeft",       L"%LOCALAPPDATA%\\Stardust-Neko-Pointers\\v3.0-60fps\\Soft-Companion-Light\\Extended\\ext-pan-left.ani",      IDC_SIZEWE},
    {CursorKind::PanRight,      L"PanRight",      L"%LOCALAPPDATA%\\Stardust-Neko-Pointers\\v3.0-60fps\\Soft-Companion-Light\\Extended\\ext-pan-right.ani",     IDC_SIZEWE},
    {CursorKind::Grab,          L"Grab",          L"%LOCALAPPDATA%\\Stardust-Neko-Pointers\\v3.0-60fps\\Soft-Companion-Light\\Extended\\ext-grab.ani",         IDC_HAND},
    {CursorKind::Grabbing,      L"Grabbing",      L"%LOCALAPPDATA%\\Stardust-Neko-Pointers\\v3.0-60fps\\Soft-Companion-Light\\Extended\\ext-grabbing.ani",     IDC_SIZEALL},
    {CursorKind::ZoomIn,        L"ZoomIn",        L"%LOCALAPPDATA%\\Stardust-Neko-Pointers\\v3.0-60fps\\Soft-Companion-Light\\Extended\\ext-zoom-in.ani",       IDC_CROSS},
    {CursorKind::ZoomOut,       L"ZoomOut",       L"%LOCALAPPDATA%\\Stardust-Neko-Pointers\\v3.0-60fps\\Soft-Companion-Light\\Extended\\ext-zoom-out.ani",      IDC_CROSS},
    {CursorKind::Cell,          L"Cell",          L"%LOCALAPPDATA%\\Stardust-Neko-Pointers\\v3.0-60fps\\Soft-Companion-Light\\Extended\\ext-cell.ani",         IDC_CROSS},
    {CursorKind::VerticalText,  L"VerticalText",  L"%LOCALAPPDATA%\\Stardust-Neko-Pointers\\v3.0-60fps\\Soft-Companion-Light\\Extended\\ext-vertical-text.ani", IDC_IBEAM},
    {CursorKind::Alias,         L"Alias",         L"%LOCALAPPDATA%\\Stardust-Neko-Pointers\\v3.0-60fps\\Soft-Companion-Light\\Extended\\ext-alias.ani",        IDC_ARROW},
    {CursorKind::Copy,          L"Copy",          L"%LOCALAPPDATA%\\Stardust-Neko-Pointers\\v3.0-60fps\\Soft-Companion-Light\\Extended\\ext-copy.ani",         IDC_ARROW},
    {CursorKind::ColResize,     L"ColResize",     L"%LOCALAPPDATA%\\Stardust-Neko-Pointers\\v3.0-60fps\\Soft-Companion-Light\\Extended\\ext-col-resize.ani",    IDC_SIZEWE},
    {CursorKind::RowResize,     L"RowResize",     L"%LOCALAPPDATA%\\Stardust-Neko-Pointers\\v3.0-60fps\\Soft-Companion-Light\\Extended\\ext-row-resize.ani",    IDC_SIZENS},
};

// CRITICAL LOCK ORDER: always acquire g_loadLock before g_lock; never hold g_lock here.
static HCURSOR EnsureCursorKindLoaded(CursorKind type) {
    int idx = static_cast<int>(type);
    if (idx <= static_cast<int>(CursorKind::Unknown) || idx >= static_cast<int>(CursorKind::Count)) {
        return NULL;
    }
    if (g_slotLoaded[idx].load(std::memory_order_acquire)) {
        SharedLock lock(g_lock);
        return g_settings.replacement[idx];
    }
    ExclusiveLock loadLock(g_loadLock);
    if (g_slotLoaded[idx].load(std::memory_order_acquire)) {
        SharedLock lock(g_lock);
        return g_settings.replacement[idx];
    }

    HCURSOR h = NULL;
    if (type == CursorKind::SystemArrow) {
        h = LoadCursorW(NULL, IDC_ARROW);
    } else if (type == CursorKind::SystemNo) {
        h = LoadCursorW(NULL, IDC_NO);
    } else if (type == CursorKind::SystemHand) {
        h = LoadCursorW(NULL, IDC_HAND);
    } else {
        for (const auto& t : kTypes) {
            if (t.type != type) {
                continue;
            }
            wchar_t key[128];
            wsprintfW(key, L"%s.%s", t.section, kKeepOriginalKey);
            if (Wh_GetIntSetting(key) == 0) {
                wsprintfW(key, L"%s.curFile", t.section);
                std::wstring source = WindhawkUtils::StringSetting::make(key).get();
                if (source.empty()) {
                    source = t.defaultSource;
                }
                h = LoadCursorFromSource(source);
                if (!h) {
                    h = LoadCursorW(NULL, t.fallbackIdc);
                }
                Wh_Log(L"%s: '%s' -> %p", CursorKindName(t.type), source.c_str(), h);
            }
            break;
        }
    }

    {
        ExclusiveLock lock(g_lock);
        g_settings.replacement[idx] = h;
    }
    g_slotLoaded[idx].store(true, std::memory_order_release);
    return h;
}

using SetCursor_t = decltype(&SetCursor);
static SetCursor_t SetCursor_Original;

static HCURSOR WINAPI SetCursor_Hook(HCURSOR hCursor) {
    if (!hCursor || g_inSetCursorHook || g_unloading)
        return SetCursor_Original(hCursor);
    SetCursorHookScope scope;

    bool classify = false;
    CursorKind cachedKind = CursorKind::Unknown;
    HCURSOR hRepl = NULL;
    {
        SharedLock lock(g_lock);
        bool passThrough = IsSystemCursor(hCursor);
        for (HCURSOR r : g_settings.replacement) {
            passThrough = passThrough || r == hCursor;
        }
        if (!passThrough) {
            auto it = g_classifiedCursors.find(hCursor);
            if (it != g_classifiedCursors.end()) {
                cachedKind = it->second;
                hRepl = g_settings.replacement[static_cast<int>(cachedKind)];
            } else {
                classify = true;
            }
        }
    }

    if (!classify && cachedKind != CursorKind::Unknown &&
        !g_slotLoaded[static_cast<int>(cachedKind)].load(std::memory_order_acquire)) {
        hRepl = EnsureCursorKindLoaded(cachedKind);
    }

    if (classify) {
        unsigned generation;
        {
            ExclusiveLock lock(g_lock);
            ++g_classifying[hCursor];
            generation = g_generation;
        }
        CursorKind type = ClassifyCursor(hCursor, g_isChromium);
        if (type != CursorKind::Unknown &&
            !g_slotLoaded[static_cast<int>(type)].load(std::memory_order_acquire)) {
            EnsureCursorKindLoaded(type);
        }
        {
            ExclusiveLock lock(g_lock);
            auto it = g_classifying.find(hCursor);
            if (--it->second == 0) {
                g_classifying.erase(it);
            }
            if (generation == g_generation && !g_destroying.count(hCursor)) {
                g_classifiedCursors.emplace(hCursor, type);
                hRepl = g_settings.replacement[static_cast<int>(type)];
            }
        }
    }
    return SetCursor_Original(hRepl ? hRepl : hCursor);
}

using DestroyIcon_t = decltype(&DestroyIcon);
static DestroyIcon_t DestroyIcon_Original;

static void ForgetCursor(HCURSOR hCursor, bool beforeDestroy) {
    if (g_unloading) return;
    ExclusiveLock lock(g_lock);
    g_classifiedCursors.erase(hCursor);
    if (beforeDestroy) {
        ++g_destroying[hCursor];
    } else {
        auto it = g_destroying.find(hCursor);
        if (it != g_destroying.end() && --it->second == 0) {
            g_destroying.erase(it);
        }
    }
    if (g_classifying.count(hCursor)) {
        ++g_generation;
    }
}

static BOOL WINAPI DestroyCursor_Hook(HCURSOR hCursor) {
    ForgetCursor(hCursor, true);
    BOOL result = DestroyCursor_Original(hCursor);
    ForgetCursor(hCursor, false);
    return result;
}

static BOOL WINAPI DestroyIcon_Hook(HICON hIcon) {
    ForgetCursor(static_cast<HCURSOR>(hIcon), true);
    BOOL result = DestroyIcon_Original(hIcon);
    ForgetCursor(static_cast<HCURSOR>(hIcon), false);
    return result;
}

BOOL Wh_ModInit() {
    if (IsChromiumChildProcess()) {
        return FALSE;
    }

    g_isChromium = IsChromiumProcess();
    g_oleAndShellEnabled.store(
        Wh_GetIntSetting(L"DisableOleAndShellCursors") == 0,
        std::memory_order_relaxed);

    if (!g_isChromium) {
        if (!g_oleAndShellEnabled.load(std::memory_order_relaxed)) {
            return FALSE;
        }
        if (IsExcludedNonChromiumProcess()) {
            return FALSE;
        }
        if (GetModuleHandleW(L"user32.dll") == NULL) {
            return FALSE;
        }
    }

    HMODULE user32 = GetModuleHandleW(L"user32.dll");
    auto destroyCursor = user32 ? (DestroyCursor_t)GetProcAddress(user32, "DestroyCursor") : nullptr;
    auto destroyIcon = user32 ? (DestroyIcon_t)GetProcAddress(user32, "DestroyIcon") : nullptr;
    if (!destroyCursor || !destroyIcon) {
        return FALSE;
    }
    if (!WindhawkUtils::SetFunctionHook(SetCursor, SetCursor_Hook, &SetCursor_Original)) {
        return FALSE;
    }
    if (!WindhawkUtils::SetFunctionHook(destroyCursor, DestroyCursor_Hook, &DestroyCursor_Original)) {
        return FALSE;
    }
    if ((void*)destroyIcon != (void*)destroyCursor &&
        !WindhawkUtils::SetFunctionHook(destroyIcon, DestroyIcon_Hook, &DestroyIcon_Original)) {
        return FALSE;
    }

    CacheSystemCursors();
    if (g_isChromium) {
        InitAutoscrollReferences();
        Wh_Log(L"Stardust Neko Extra Cursors v1.1.3 active in Chromium main process (lazy per-cursor)");
    } else {
        Wh_Log(L"Stardust Neko Extra Cursors v1.1.3 active in GUI/Explorer lazy mode");
    }
    return TRUE;
}

void Wh_ModBeforeUninit() {
    g_unloading = true;
}

static void CollectFileCursorsToDestroyLocked(std::vector<HCURSOR>& toDestroy) {
    CURSORINFO ci = {sizeof(ci)};
    HCURSOR active = GetCursorInfo(&ci) ? ci.hCursor : NULL;
    for (auto it = g_fileCursors.begin(); it != g_fileCursors.end();) {
        HCURSOR h = it->second;
        if (h && h != active) {
            toDestroy.push_back(h);
            it = g_fileCursors.erase(it);
        } else if (!h) {
            it = g_fileCursors.erase(it);
        } else {
            ++it;
        }
    }
}

static void DestroyCollectedCursors(const std::vector<HCURSOR>& cursors) {
    auto destroyFn = g_unloading.load(std::memory_order_acquire)
                         ? DestroyCursor
                         : (DestroyCursor_Original ? DestroyCursor_Original : DestroyCursor);
    for (HCURSOR h : cursors) {
        if (h) {
            destroyFn(h);
        }
    }
}

void Wh_ModUninit() {
    std::vector<HCURSOR> toDestroy;
    {
        ExclusiveLock loadLock(g_loadLock);
        ExclusiveLock lock(g_lock);
        for (int i = 0; i < static_cast<int>(CursorKind::Count); ++i) {
            g_settings.replacement[i] = NULL;
            g_slotLoaded[i].store(false, std::memory_order_release);
        }
        g_classifiedCursors.clear();
        g_systemCursors.clear();
        CollectFileCursorsToDestroyLocked(toDestroy);
    }
    DestroyCollectedCursors(toDestroy);
}

void Wh_ModSettingsChanged() {
    g_oleAndShellEnabled.store(
        Wh_GetIntSetting(L"DisableOleAndShellCursors") == 0,
        std::memory_order_relaxed);
    std::vector<HCURSOR> toDestroy;
    {
        ExclusiveLock loadLock(g_loadLock);
        ExclusiveLock lock(g_lock);
        for (int i = 0; i < static_cast<int>(CursorKind::Count); ++i) {
            g_settings.replacement[i] = NULL;
            g_slotLoaded[i].store(false, std::memory_order_release);
        }
        g_classifiedCursors.clear();
        CacheSystemCursors();
        ++g_generation;
        CollectFileCursorsToDestroyLocked(toDestroy);
    }
    DestroyCollectedCursors(toDestroy);
}
