// Ignis — lo minimo de la interfaz plana de Steamworks que usa el juego: nombres de funciones, numeros de aviso y estructuras.
// Escrito a partir de la documentacion publica: no incluye archivos de Valve. Los tamanos se comprobaron contra los encabezados del SDK.
#pragma once
#include <cstdint>

namespace ig::sw {
using Call = uint64_t; using Item = uint64_t; using Upd = uint64_t;
// Las estructuras de los avisos van empaquetadas a 4 bytes en Linux y a 8 en Windows.
#ifdef _WIN32
#pragma pack(push, 8)
#else
#pragma pack(push, 4)
#endif
struct Msg { int32_t user, id; uint8_t* data; int32_t size; };
struct CallDone { static constexpr int ID = 703; Call call; int32_t cb; uint32_t size; };
struct Closing { static constexpr int ID = 704; };
struct TextDone { static constexpr int ID = 714; bool sent; uint32_t len, app; };
struct FloatTextDone { static constexpr int ID = 738; };
struct Overlay { static constexpr int ID = 331; uint8_t active; bool byUser; uint32_t app, pid; };
struct StatsStored { static constexpr int ID = 1102; uint64_t game; int32_t result; };
struct AchStored { static constexpr int ID = 1103; uint64_t game; bool group; char name[128]; uint32_t cur, max; };
struct ShotReady { static constexpr int ID = 2301; uint32_t shot; int32_t result; };
struct ShotAsked { static constexpr int ID = 2302; };
struct ItemMade { static constexpr int ID = 3403; int32_t result; Item item; bool legal; };
struct ItemSent { static constexpr int ID = 3404; int32_t result; bool legal; Item item; };
struct ItemHere { static constexpr int ID = 3405; uint32_t app; Item item; uint64_t legacy, manifest; };
struct ItemDown { static constexpr int ID = 3406; uint32_t app; Item item; int32_t result; };
struct SubsChanged { static constexpr int ID = 3418; uint32_t app; };
struct Strings { const char** v; int32_t n; };
#pragma pack(pop)
enum : int { OK = 1 };                                                                             // EResult
enum : uint32_t { SUBSCRIBED = 1, INSTALLED = 4, NEEDS_UPDATE = 8, DOWNLOADING = 16, PENDING = 32 };   // EItemState
}

// X(devuelve, nombre, argumentos). S: puntero opaco de cada interfaz.
#define IG_STEAM_CORE(X) \
    X(int, SteamAPI_InitFlat, (char(*)[1024])) X(void, SteamAPI_Shutdown, ()) X(bool, SteamAPI_RestartAppIfNecessary, (uint32_t)) X(int32_t, SteamAPI_GetHSteamPipe, ()) \
    X(void, SteamAPI_ManualDispatch_Init, ()) X(void, SteamAPI_ManualDispatch_RunFrame, (int32_t)) X(bool, SteamAPI_ManualDispatch_GetNextCallback, (int32_t, ig::sw::Msg*)) \
    X(void, SteamAPI_ManualDispatch_FreeLastCallback, (int32_t)) X(bool, SteamAPI_ManualDispatch_GetAPICallResult, (int32_t, ig::sw::Call, void*, int, int, bool*))
#define IG_STEAM_IFACES(X) \
    X(void*, SteamAPI_SteamFriends_v018, ()) X(void*, SteamAPI_SteamUtils_v010, ()) X(void*, SteamAPI_SteamApps_v009, ()) \
    X(void*, SteamAPI_SteamUserStats_v013, ()) X(void*, SteamAPI_SteamScreenshots_v003, ()) X(void*, SteamAPI_SteamUGC_v021, ())
#define IG_STEAM_FUNCS(X) \
    X(bool, SteamAPI_ISteamUserStats_GetStatInt32, (void*, const char*, int32_t*)) X(bool, SteamAPI_ISteamUserStats_GetStatFloat, (void*, const char*, float*)) \
    X(bool, SteamAPI_ISteamUserStats_SetStatInt32, (void*, const char*, int32_t)) X(bool, SteamAPI_ISteamUserStats_SetStatFloat, (void*, const char*, float)) \
    X(bool, SteamAPI_ISteamUserStats_GetAchievement, (void*, const char*, bool*)) X(bool, SteamAPI_ISteamUserStats_SetAchievement, (void*, const char*)) \
    X(bool, SteamAPI_ISteamUserStats_ResetAllStats, (void*, bool)) X(bool, SteamAPI_ISteamUserStats_StoreStats, (void*)) X(bool, SteamAPI_ISteamUserStats_IndicateAchievementProgress, (void*, const char*, uint32_t, uint32_t)) \
    X(bool, SteamAPI_ISteamFriends_SetRichPresence, (void*, const char*, const char*)) X(void, SteamAPI_ISteamFriends_ClearRichPresence, (void*)) X(const char*, SteamAPI_ISteamFriends_GetPersonaName, (void*)) \
    X(void, SteamAPI_ISteamFriends_ActivateGameOverlay, (void*, const char*)) X(void, SteamAPI_ISteamFriends_ActivateGameOverlayToWebPage, (void*, const char*, int)) \
    X(bool, SteamAPI_ISteamUtils_IsOverlayEnabled, (void*)) X(bool, SteamAPI_ISteamUtils_IsSteamRunningOnSteamDeck, (void*)) X(bool, SteamAPI_ISteamUtils_IsSteamInBigPictureMode, (void*)) X(uint32_t, SteamAPI_ISteamUtils_GetAppID, (void*)) \
    X(bool, SteamAPI_ISteamUtils_ShowFloatingGamepadTextInput, (void*, int, int, int, int, int)) X(bool, SteamAPI_ISteamUtils_DismissFloatingGamepadTextInput, (void*)) \
    X(const char*, SteamAPI_ISteamApps_GetCurrentGameLanguage, (void*)) X(int, SteamAPI_ISteamApps_GetAppBuildId, (void*)) \
    X(uint32_t, SteamAPI_ISteamScreenshots_WriteScreenshot, (void*, void*, uint32_t, int, int)) X(uint32_t, SteamAPI_ISteamScreenshots_AddScreenshotToLibrary, (void*, const char*, const char*, int, int)) \
    X(void, SteamAPI_ISteamScreenshots_HookScreenshots, (void*, bool)) X(bool, SteamAPI_ISteamScreenshots_SetLocation, (void*, uint32_t, const char*)) \
    X(ig::sw::Call, SteamAPI_ISteamUGC_CreateItem, (void*, uint32_t, int)) X(ig::sw::Call, SteamAPI_ISteamUGC_DeleteItem, (void*, ig::sw::Item)) X(ig::sw::Upd, SteamAPI_ISteamUGC_StartItemUpdate, (void*, uint32_t, ig::sw::Item)) \
    X(bool, SteamAPI_ISteamUGC_SetItemTitle, (void*, ig::sw::Upd, const char*)) X(bool, SteamAPI_ISteamUGC_SetItemDescription, (void*, ig::sw::Upd, const char*)) X(bool, SteamAPI_ISteamUGC_SetItemMetadata, (void*, ig::sw::Upd, const char*)) \
    X(bool, SteamAPI_ISteamUGC_SetItemVisibility, (void*, ig::sw::Upd, int)) X(bool, SteamAPI_ISteamUGC_SetItemTags, (void*, ig::sw::Upd, const ig::sw::Strings*, bool)) \
    X(bool, SteamAPI_ISteamUGC_SetItemContent, (void*, ig::sw::Upd, const char*)) X(bool, SteamAPI_ISteamUGC_SetItemPreview, (void*, ig::sw::Upd, const char*)) \
    X(ig::sw::Call, SteamAPI_ISteamUGC_SubmitItemUpdate, (void*, ig::sw::Upd, const char*)) X(int, SteamAPI_ISteamUGC_GetItemUpdateProgress, (void*, ig::sw::Upd, uint64_t*, uint64_t*)) \
    X(ig::sw::Call, SteamAPI_ISteamUGC_UnsubscribeItem, (void*, ig::sw::Item)) X(uint32_t, SteamAPI_ISteamUGC_GetNumSubscribedItems, (void*, bool)) X(uint32_t, SteamAPI_ISteamUGC_GetSubscribedItems, (void*, ig::sw::Item*, uint32_t, bool)) \
    X(uint32_t, SteamAPI_ISteamUGC_GetItemState, (void*, ig::sw::Item)) X(bool, SteamAPI_ISteamUGC_GetItemInstallInfo, (void*, ig::sw::Item, uint64_t*, char*, uint32_t, uint32_t*)) X(bool, SteamAPI_ISteamUGC_DownloadItem, (void*, ig::sw::Item, bool))
