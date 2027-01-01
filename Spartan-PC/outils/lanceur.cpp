// Spartan.exe : le jeu d'un double-clic, avec son icône et sans fenêtre noire. construire.ps1 le compile et installer.ps1 le met à côté de
// Spartan.cmd, qui fait tout le travail : ce programme le lance sans le montrer, affiche ses messages dans une fenêtre, et attend la fin du
// jeu, pour que Steam le voie ouvert. Les options passent telles quelles : Spartan.exe --fullscreen, Spartan.exe --version.
#include <windows.h>
#include <string>

// les messages en français sur un Windows en français, en anglais ailleurs, comme ceux de Spartan.cmd ; « set LANGUE=fr » force le choix
static std::wstring dit(const std::wstring &francais, const std::wstring &anglais) {
    wchar_t langue[16];
    const DWORD lettres = GetEnvironmentVariableW(L"LANGUE", langue, 16);
    const bool fr = lettres >= 2 && lettres < 16 ? _wcsnicmp(langue, L"fr", 2) == 0 : PRIMARYLANGID(GetUserDefaultUILanguage()) == LANG_FRENCH;
    return fr ? francais : anglais;
}

int WINAPI wWinMain(HINSTANCE, HINSTANCE, wchar_t *options, int) {
    const auto montre = [](const std::wstring &texte, UINT genre) { MessageBoxW(nullptr, texte.c_str(), L"Spartan-forever", genre); };
    std::wstring ici(32768, L'\0'), cmd(MAX_PATH, L'\0');
    ici.resize(GetModuleFileNameW(nullptr, ici.data(), static_cast<DWORD>(ici.size())));
    ici.resize(ici.rfind(L'\\') + 1);
    cmd.resize(GetSystemDirectoryW(cmd.data(), static_cast<UINT>(cmd.size())));
    cmd += L"\\cmd.exe";
    // /u : cmd répond en Unicode, donc avec les accents des chemins ; /s et ses guillemets en plus : un chemin qui contient « & » reste entier
    std::wstring ligne = L"cmd.exe /d /u /s /c \"\"" + ici + L"Spartan.cmd\" " + options + L"\"";
    SetEnvironmentVariableW(L"SPARTAN_EXE", L"1");  // Spartan.cmd attend alors la fin du jeu, et n'attend plus de touche après un message
    AllowSetForegroundWindow(ASFW_ANY);             // la fenêtre du jeu peut passer devant, comme si on l'avait ouverte soi-même
    SetProcessDPIAware();                           // des messages nets sur un écran agrandi par Windows

    SECURITY_ATTRIBUTES transmis{sizeof transmis, nullptr, TRUE};
    HANDLE lecture = nullptr, ecriture = nullptr;
    STARTUPINFOW depart{};
    PROCESS_INFORMATION travail{};
    depart.cb = sizeof depart;
    depart.dwFlags = STARTF_USESTDHANDLES;
    depart.hStdInput = CreateFileW(L"NUL", GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE, &transmis, OPEN_EXISTING, 0, nullptr);
    if (CreatePipe(&lecture, &ecriture, &transmis, 0)) SetHandleInformation(lecture, HANDLE_FLAG_INHERIT, 0);
    depart.hStdOutput = depart.hStdError = ecriture;
    if (!CreateProcessW(cmd.c_str(), ligne.data(), nullptr, nullptr, TRUE, CREATE_NO_WINDOW, nullptr, nullptr, &depart, &travail)) {
        const std::wstring erreur = std::to_wstring(GetLastError());
        montre(dit(L"Windows n'a pas pu lancer Spartan.cmd (erreur " + erreur + L").", L"Windows could not start Spartan.cmd (error " + erreur + L")."), MB_ICONERROR);
        return 1;
    }
    CloseHandle(ecriture);

    std::string octets;
    char bloc[4096];
    for (DWORD lus = 0; ReadFile(lecture, bloc, sizeof bloc, &lus, nullptr) && lus;) octets.append(bloc, lus);  // jusqu'à la fin du jeu
    DWORD code = 1;
    WaitForSingleObject(travail.hProcess, INFINITE);
    GetExitCodeProcess(travail.hProcess, &code);
    std::wstring texte(octets.size() / sizeof(wchar_t), L'\0');
    CopyMemory(texte.data(), octets.data(), texte.size() * sizeof(wchar_t));
    if (texte.empty())
        texte = dit(L"Le jeu s'est arrêté sur une erreur (" + std::to_wstring(code) + L"). Le dernier fichier de partie\\logs dit pourquoi.",
                    L"The game stopped on an error (" + std::to_wstring(code) + L"). The newest file in partie\\logs says why.");
    if (code) montre(texte, MB_ICONERROR);
    else if (std::wstring(options).find(L"--version") == 0) montre(texte, MB_ICONINFORMATION);
    return static_cast<int>(code);
}
