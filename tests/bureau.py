"""Un bureau Windows que personne ne voit : un programme y ouvre ses vraies fenêtres sans déranger l'écran."""
import ctypes as C
import os
import subprocess
import threading
import time
from ctypes import wintypes as W


class Depart(C.Structure):    # STARTUPINFOW : subprocess ne sait pas choisir le bureau
    _fields_ = [('taille', W.DWORD), ('reserve', W.LPWSTR), ('bureau', W.LPWSTR), ('titre', W.LPWSTR), ('reste', W.DWORD * 7), ('drapeaux', W.DWORD),
                ('montre', W.WORD), ('taille2', W.WORD), ('reserve2', C.c_void_p), ('entree', W.HANDLE), ('sortie', W.HANDLE), ('erreurs', W.HANDLE)]


class Programme(C.Structure):    # PROCESS_INFORMATION
    _fields_ = [('processus', W.HANDLE), ('fil', W.HANDLE), ('pid', W.DWORD), ('tid', W.DWORD)]


def lance(*mots, delai=60):
    """lance un programme sur un bureau caché et ferme chaque message qu'il affiche ; rend son code de sortie et les textes de ces messages"""
    k, u = C.WinDLL('kernel32', use_last_error=True), C.WinDLL('user32', use_last_error=True)
    k.CreateProcessW.argtypes = [W.LPCWSTR, W.LPWSTR, C.c_void_p, C.c_void_p, W.BOOL, W.DWORD, C.c_void_p, W.LPCWSTR, C.c_void_p, C.c_void_p]
    k.WaitForSingleObject.argtypes, k.TerminateProcess.argtypes = [W.HANDLE, W.DWORD], [W.HANDLE, W.UINT]
    k.GetExitCodeProcess.argtypes, k.CloseHandle.argtypes = [W.HANDLE, C.POINTER(W.DWORD)], [W.HANDLE]
    u.CreateDesktopW.restype, u.CreateDesktopW.argtypes = W.HANDLE, [W.LPCWSTR, C.c_void_p, C.c_void_p, W.DWORD, W.DWORD, C.c_void_p]
    u.SetThreadDesktop.argtypes = u.CloseDesktop.argtypes = [W.HANDLE]
    u.FindWindowW.restype, u.FindWindowW.argtypes = W.HWND, [W.LPCWSTR, W.LPCWSTR]
    u.GetDlgItem.restype, u.GetDlgItem.argtypes = W.HWND, [W.HWND, C.c_int]
    u.IsWindowVisible.argtypes = [W.HWND]
    u.SendMessageW.argtypes, u.PostMessageW.argtypes = [W.HWND, W.UINT, W.WPARAM, C.c_void_p], [W.HWND, W.UINT, W.WPARAM, W.LPARAM]
    resultat, erreurs = [], []

    def travail():    # dans un fil à part : seul un fil sans fenêtre peut changer de bureau, et on ne lit que les fenêtres du sien
        nom = f'spartan-essais-{os.getpid()}'
        bureau = u.CreateDesktopW(nom, None, None, 0, 0x10000000, None)
        depart, p, code, textes = Depart(taille=C.sizeof(Depart), bureau=nom), Programme(), W.DWORD(), []
        ligne = C.create_unicode_buffer(subprocess.list2cmdline([str(m) for m in mots]))
        if not bureau or not u.SetThreadDesktop(bureau) or not k.CreateProcessW(None, ligne, None, None, False, 0, None, None, C.byref(depart), C.byref(p)):
            erreurs.append(C.WinError(C.get_last_error()))
            return
        fin = time.monotonic() + delai
        while k.WaitForSingleObject(p.processus, 50):
            boite = u.FindWindowW('#32770', None)
            if boite and u.IsWindowVisible(boite):    # pas encore visible : son texte n'y est pas encore non plus
                texte = C.create_unicode_buffer(4096)
                u.SendMessageW(u.GetDlgItem(boite, 0xFFFF), 0x000D, 4096, texte)    # WM_GETTEXT
                textes.append(texte.value)
                u.PostMessageW(boite, 0x0010, 0, 0)    # WM_CLOSE
                while u.FindWindowW('#32770', None) == boite and time.monotonic() < fin:
                    time.sleep(.02)
            if time.monotonic() > fin:
                k.TerminateProcess(p.processus, 99)
                erreurs.append(TimeoutError(f'toujours ouvert après {delai} s ; messages : {textes}'))
        k.GetExitCodeProcess(p.processus, C.byref(code))
        k.CloseHandle(p.processus)
        k.CloseHandle(p.fil)
        resultat[:] = [code.value, textes]
    fil = threading.Thread(target=travail)
    fil.start()
    fil.join()
    if erreurs:
        raise erreurs[0]
    return resultat
