// idris_booster.cpp - Unified Win32 C++17 System, Cache, RAM & Input Optimizer
// Compile with MinGW-w64:
//   x86_64-w64-mingw32-g++ -O2 -static -std=c++17 idris_booster.cpp -o idris_booster.exe -lwinmm -lpsapi -ladvapi32
// Or MSVC:
//   cl /O2 /EHsc /std:c++17 idris_booster.cpp winmm.lib psapi.lib advapi32.lib

#ifndef _WIN32_WINNT
#define _WIN32_WINNT 0x0A00
#endif

#include <windows.h>
#include <mmsystem.h>
#include <tlhelp32.h>
#include <psapi.h>

#include <atomic>
#include <chrono>
#include <cstdint>
#include <cwctype>
#include <filesystem>
#include <iomanip>
#include <iostream>
#include <string>
#include <vector>

namespace fs = std::filesystem;

namespace {

std::atomic<bool> g_running{true};

BOOL WINAPI ConsoleCtrlHandler(DWORD ctrlType) {
    if (ctrlType == CTRL_C_EVENT || ctrlType == CTRL_BREAK_EVENT || ctrlType == CTRL_CLOSE_EVENT) {
        g_running.store(false);
        return TRUE;
    }
    return FALSE;
}

std::wstring GetEnvVar(const wchar_t* name) {
    DWORD len = GetEnvironmentVariableW(name, nullptr, 0);
    if (len == 0) {
        return L"";
    }
    std::wstring buf(len, L'\0');
    DWORD written = GetEnvironmentVariableW(name, &buf[0], len);
    if (written == 0) {
        return L"";
    }
    buf.resize(written);
    return buf;
}

std::wstring ToLower(std::wstring s) {
    for (auto& ch : s) {
        ch = static_cast<wchar_t>(std::towlower(ch));
    }
    return s;
}

bool EqualsIgnoreCase(const std::wstring& a, const std::wstring& b) {
    if (a.size() != b.size()) {
        return false;
    }
    for (size_t i = 0; i < a.size(); ++i) {
        if (std::towlower(a[i]) != std::towlower(b[i])) {
            return false;
        }
    }
    return true;
}

struct CleanupStats {
    uint64_t filesRemoved = 0;
    uint64_t bytesFreed = 0;
};

void CleanDirectory(const fs::path& dir, bool onlyOlderThanOneHour, CleanupStats& stats) {
    std::error_code ec;
    if (!fs::exists(dir, ec) || !fs::is_directory(dir, ec)) {
        return;
    }

    const auto now = fs::file_time_type::clock::now();
    const auto oneHour = std::chrono::hours(1);

    std::vector<fs::path> dirsToRemove;
    fs::recursive_directory_iterator it(
        dir, fs::directory_options::skip_permission_denied, ec
    );
    fs::recursive_directory_iterator end;

    while (it != end) {
        std::error_code entryEc;
        const fs::directory_entry& entry = *it;
        const fs::path p = entry.path();

        if (entry.is_directory(entryEc)) {
            dirsToRemove.push_back(p);
        } else if (entry.is_regular_file(entryEc) || entry.is_symlink(entryEc)) {
            bool shouldDelete = true;
            if (onlyOlderThanOneHour) {
                auto mtime = entry.last_write_time(entryEc);
                if (!entryEc && (now - mtime) < oneHour) {
                    shouldDelete = false;
                }
            }
            if (shouldDelete) {
                uint64_t sz = entry.file_size(entryEc);
                if (entryEc) {
                    sz = 0;
                }
                if (fs::remove(p, entryEc) && !entryEc) {
                    ++stats.filesRemoved;
                    stats.bytesFreed += sz;
                }
            }
        }
        it.increment(ec);
        if (ec) {
            ec.clear();
        }
    }

    for (auto rit = dirsToRemove.rbegin(); rit != dirsToRemove.rend(); ++rit) {
        std::error_code rmEc;
        if (fs::is_empty(*rit, rmEc) && !rmEc) {
            fs::remove(*rit, rmEc);
        }
    }
}

void RunModuleA_CacheAndTempCleanup() {
    std::cout << "[Module A] Cleaning shader caches, Naraka crashes, and stale temp files...\n";
    CleanupStats stats;
    const std::wstring localAppData = GetEnvVar(L"LOCALAPPDATA");
    const std::wstring tempDir = GetEnvVar(L"TEMP");

    if (!localAppData.empty()) {
        const fs::path base(localAppData);
        CleanDirectory(base / L"NVIDIA" / L"DXCache", false, stats);
        CleanDirectory(base / L"NVIDIA" / L"GLCache", false, stats);
        CleanDirectory(base / L"D3DSCache", false, stats);
        CleanDirectory(base / L"24Entertainment" / L"Naraka" / L"Crashes", false, stats);
    }
    if (!tempDir.empty()) {
        CleanDirectory(fs::path(tempDir), true, stats);
    }

    const double mbFreed = static_cast<double>(stats.bytesFreed) / (1024.0 * 1024.0);
    std::cout << "  -> Removed " << stats.filesRemoved << " files, freed "
              << std::fixed << std::setprecision(2) << mbFreed << " MB.\n";
}

void RunModuleB_DnsFlush() {
    std::cout << "[Module B] Flushing Windows DNS resolver cache...\n";
    HMODULE hDns = LoadLibraryW(L"dnsapi.dll");
    if (!hDns) {
        std::cout << "  -> Warning: could not load dnsapi.dll.\n";
        return;
    }
    using DnsFlushFn = BOOL(WINAPI*)();
    auto fnFlush = reinterpret_cast<DnsFlushFn>(GetProcAddress(hDns, "DnsFlushResolverCache"));
    if (fnFlush && fnFlush()) {
        std::cout << "  -> DNS resolver cache flushed.\n";
    } else {
        std::cout << "  -> DnsFlushResolverCache unavailable or returned false.\n";
    }
    FreeLibrary(hDns);
}

void DisableChromeBackgroundMode() {
    HKEY hKey = nullptr;
    LONG res = RegCreateKeyExW(
        HKEY_CURRENT_USER,
        L"Software\\Policies\\Google\\Chrome",
        0,
        nullptr,
        REG_OPTION_NON_VOLATILE,
        KEY_SET_VALUE,
        nullptr,
        &hKey,
        nullptr
    );
    if (res == ERROR_SUCCESS && hKey != nullptr) {
        DWORD val = 0;
        RegSetValueExW(
            hKey,
            L"BackgroundModeEnabled",
            0,
            REG_DWORD,
            reinterpret_cast<const BYTE*>(&val),
            sizeof(val)
        );
        RegCloseKey(hKey);
    }
}

void RunModuleC_BloatAndRamReclaim() {
    std::cout << "[Module C] Removing background bloat and reclaiming idle RAM...\n";
    MEMORYSTATUSEX memBefore{};
    memBefore.dwLength = sizeof(memBefore);
    GlobalMemoryStatusEx(&memBefore);

    DisableChromeBackgroundMode();

    const std::vector<std::wstring> bloatProcs = {
        L"chrome.exe",
        L"chromeenterprisecompanion.exe",
        L"googleupdate.exe",
        L"lghub.exe",
        L"lghub_agent.exe",
        L"lghub_system_tray.exe",
        L"lghub_updater.exe",
    };
    const std::vector<std::wstring> preserveProcs = {
        L"discord.exe",
        L"steam.exe",
        L"explorer.exe",
        L"narakabladepoint.exe",
        L"idris_booster.exe",
    };

    const DWORD selfPid = GetCurrentProcessId();
    uint64_t killedCount = 0;
    uint64_t trimmedCount = 0;

    HANDLE snap = CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0);
    if (snap != INVALID_HANDLE_VALUE) {
        PROCESSENTRY32W pe{};
        pe.dwSize = sizeof(pe);
        if (Process32FirstW(snap, &pe)) {
            do {
                if (pe.th32ProcessID <= 4 || pe.th32ProcessID == selfPid) {
                    continue;
                }
                const std::wstring exeLower = ToLower(pe.szExeFile);

                bool isBloat = false;
                for (const auto& b : bloatProcs) {
                    if (exeLower == b) {
                        isBloat = true;
                        break;
                    }
                }
                if (isBloat) {
                    HANDLE hProc = OpenProcess(PROCESS_TERMINATE, FALSE, pe.th32ProcessID);
                    if (hProc) {
                        if (TerminateProcess(hProc, 0)) {
                            ++killedCount;
                        }
                        CloseHandle(hProc);
                    }
                    continue;
                }

                bool isPreserved = false;
                for (const auto& p : preserveProcs) {
                    if (exeLower == p) {
                        isPreserved = true;
                        break;
                    }
                }
                if (isPreserved) {
                    continue;
                }

                HANDLE hProc = OpenProcess(
                    PROCESS_QUERY_INFORMATION | PROCESS_SET_QUOTA, FALSE, pe.th32ProcessID
                );
                if (hProc) {
                    if (EmptyWorkingSet(hProc) ||
                        SetProcessWorkingSetSize(hProc, static_cast<SIZE_T>(-1), static_cast<SIZE_T>(-1))) {
                        ++trimmedCount;
                    }
                    CloseHandle(hProc);
                }
            } while (Process32NextW(snap, &pe));
        }
        CloseHandle(snap);
    }

    MEMORYSTATUSEX memAfter{};
    memAfter.dwLength = sizeof(memAfter);
    GlobalMemoryStatusEx(&memAfter);

    const double totalGb = static_cast<double>(memAfter.ullTotalPhys) / (1024.0 * 1024.0 * 1024.0);
    const double freeBeforeGb = static_cast<double>(memBefore.ullAvailPhys) / (1024.0 * 1024.0 * 1024.0);
    const double freeAfterGb = static_cast<double>(memAfter.ullAvailPhys) / (1024.0 * 1024.0 * 1024.0);
    const double reclaimedGb = freeAfterGb - freeBeforeGb;

    std::cout << std::fixed << std::setprecision(2)
              << "  -> Terminated " << killedCount << " bloat processes, trimmed "
              << trimmedCount << " working sets.\n"
              << "  -> Total RAM: " << totalGb << " GB | Free before: " << freeBeforeGb
              << " GB | Free after: " << freeAfterGb << " GB | Net reclaimed: "
              << (reclaimedGb >= 0.0 ? "+" : "") << reclaimedGb << " GB.\n";
}

void ClearAccessibilityKeyDelays() {
    STICKYKEYS sk{};
    sk.cbSize = sizeof(sk);
    if (SystemParametersInfoW(SPI_GETSTICKYKEYS, sizeof(sk), &sk, 0)) {
        sk.dwFlags &= ~(SKF_STICKYKEYSON | SKF_HOTKEYACTIVE | SKF_CONFIRMHOTKEY);
        SystemParametersInfoW(SPI_SETSTICKYKEYS, sizeof(sk), &sk, 0);
    }

    FILTERKEYS fk{};
    fk.cbSize = sizeof(fk);
    if (SystemParametersInfoW(SPI_GETFILTERKEYS, sizeof(fk), &fk, 0)) {
        fk.dwFlags &= ~(FKF_FILTERKEYSON | FKF_HOTKEYACTIVE | FKF_CONFIRMHOTKEY);
        SystemParametersInfoW(SPI_SETFILTERKEYS, sizeof(fk), &fk, 0);
    }
}

void BoostNarakaProcess(bool verbose) {
    HANDLE snap = CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0);
    if (snap == INVALID_HANDLE_VALUE) {
        return;
    }

    PROCESSENTRY32W pe{};
    pe.dwSize = sizeof(pe);
    bool found = false;
    if (Process32FirstW(snap, &pe)) {
        do {
            if (EqualsIgnoreCase(pe.szExeFile, L"NarakaBladepoint.exe")) {
                found = true;
                HANDLE hProc = OpenProcess(
                    PROCESS_SET_INFORMATION | PROCESS_QUERY_INFORMATION, FALSE, pe.th32ProcessID
                );
                if (hProc) {
                    SetPriorityClass(hProc, HIGH_PRIORITY_CLASS);
                    PROCESS_POWER_THROTTLING_STATE ppts{};
                    ppts.Version = PROCESS_POWER_THROTTLING_CURRENT_VERSION;
                    ppts.ControlMask = PROCESS_POWER_THROTTLING_EXECUTION_SPEED;
                    ppts.StateMask = 0;
                    SetProcessInformation(hProc, ProcessPowerThrottling, &ppts, sizeof(ppts));
                    CloseHandle(hProc);
                    if (verbose) {
                        std::cout << "  -> NarakaBladepoint.exe (PID " << pe.th32ProcessID
                                  << ") locked to HIGH_PRIORITY_CLASS with EcoQoS disabled.\n";
                    }
                }
            }
        } while (Process32NextW(snap, &pe));
    }
    CloseHandle(snap);

    if (verbose && !found) {
        std::cout << "  -> NarakaBladepoint.exe not running yet (will auto-boost when detected).\n";
    }
}

void RunModuleD_TimerAndInputBoost() {
    std::cout << "[Module D] Applying 1.0 ms timer resolution and input latency boost...\n";
    ClearAccessibilityKeyDelays();
    timeBeginPeriod(1);

    HMODULE hNt = GetModuleHandleW(L"ntdll.dll");
    if (hNt) {
        using NtSetTimerResolutionFn = LONG(NTAPI*)(ULONG, BOOLEAN, PULONG);
        auto fnNtTimer = reinterpret_cast<NtSetTimerResolutionFn>(
            GetProcAddress(hNt, "NtSetTimerResolution")
        );
        if (fnNtTimer) {
            ULONG currentRes = 0;
            fnNtTimer(10000, TRUE, &currentRes);
        }
    }

    BoostNarakaProcess(true);
}

void RunModuleE_ConfigBundleCheck() {
    std::cout << "[Module E] Checking 5-file config bundle...\n";
    const std::vector<std::wstring> files = {
        L"config.cfg",
        L"SkillInfos.bin",
        L"ComboInfos.bin",
        L"learned.bin",
        L"Style.bin",
    };

    fs::path bundleDir = fs::current_path();
    if (fs::exists(bundleDir / L"tuned_output") && fs::is_directory(bundleDir / L"tuned_output")) {
        bundleDir /= L"tuned_output";
    }

    int present = 0;
    for (const auto& name : files) {
        std::error_code ec;
        if (fs::exists(bundleDir / name, ec) && !ec) {
            ++present;
        }
    }

    std::cout << "  -> Bundle directory: " << bundleDir.string()
              << " (" << present << "/" << files.size() << " files present)\n";
}

}  // namespace

int wmain(int argc, wchar_t* argv[]) {
    bool once = false;
    for (int i = 1; i < argc; ++i) {
        if (EqualsIgnoreCase(argv[i], L"--once")) {
            once = true;
        }
    }

    SetConsoleCtrlHandler(ConsoleCtrlHandler, TRUE);

    std::cout << "=== Idris All-in-One Win32 Booster ===\n";
    RunModuleA_CacheAndTempCleanup();
    RunModuleB_DnsFlush();
    RunModuleC_BloatAndRamReclaim();
    RunModuleD_TimerAndInputBoost();
    RunModuleE_ConfigBundleCheck();

    if (!once) {
        std::cout << "\n[HOLD] 1.0 ms timer resolution active. Keep this window open during your match.\n"
                  << "       Press Ctrl+C or close window to exit cleanly.\n";
        while (g_running.load()) {
            Sleep(5000);
            if (!g_running.load()) {
                break;
            }
            BoostNarakaProcess(false);
        }
    }

    timeEndPeriod(1);
    std::cout << "[EXIT] Restored Windows timer resolution cleanly.\n";
    return 0;
}
