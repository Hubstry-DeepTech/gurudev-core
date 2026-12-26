"""Processo auxiliar que aplica os limites e so entao executa codigo GuruDev.

E iniciado por `assistente.executor` num processo novo, com uma unica thread.
Os limites valem para o proprio processo, sem `preexec_fn`, que pode travar
quando quem chama usa varias threads (como o servidor do Assistente).

Falha fechada: se uma protecao obrigatoria nao puder ser aplicada e conferida,
o programa nao comeca, e o processo termina com CODIGO_RECUSA.

Protecoes obrigatorias:
- Linux: memoria, CPU e tamanho de arquivo (`setrlimit`);
- Windows: memoria, CPU e numero de processos (job object);
- macOS: CPU e tamanho de arquivo, mais a memoria, que o sistema nao permite
  limitar. Por isso a execucao e recusada no macOS, salvo com a opcao
  explicita `--sem-limite-de-memoria`, para desenvolvimento.

Isto nao substitui isolamento no nivel do sistema operacional.
"""

import sys

MARCA = "GURUDEV-ISOLAMENTO:"
CODIGO_RECUSA = 97
MEMORIA = 512 * 2**20  # bytes
ARQUIVO = 2**20  # bytes

OBRIGATORIAS = {
    "linux": ("memoria", "cpu", "arquivo"),
    "darwin": ("memoria", "cpu", "arquivo"),
    "win32": ("memoria", "cpu", "processos"),
}


def _aplicar_rlimit(mod_resource, recurso, valor):
    """Aplica e confere um limite; respeita um maximo ja menor."""
    try:
        _, maximo = mod_resource.getrlimit(recurso)
        if maximo != mod_resource.RLIM_INFINITY:
            valor = min(valor, maximo)
        mod_resource.setrlimit(recurso, (valor, valor))
        return mod_resource.getrlimit(recurso) == (valor, valor)
    except (AttributeError, OSError, ValueError):
        return False


def _limites_posix(cpu, plataforma, mod_resource=None):
    if mod_resource is None:
        try:
            import resource as mod_resource
        except ImportError:
            return {}
    pedidos = {"cpu": ("RLIMIT_CPU", cpu), "arquivo": ("RLIMIT_FSIZE", ARQUIVO)}
    # RLIMIT_AS nao funciona no macOS (EINVAL ou processo abortado).
    if plataforma == "linux":
        pedidos["memoria"] = ("RLIMIT_AS", MEMORIA)
    aplicados = {}
    for nome, (constante, valor) in pedidos.items():
        recurso = getattr(mod_resource, constante, None)
        aplicados[nome] = recurso is not None and _aplicar_rlimit(
            mod_resource, recurso, valor
        )
    return aplicados


# Marcas de JOBOBJECT_BASIC_LIMIT_INFORMATION e unidade do tempo de CPU.
JOB_TEMPO, JOB_PROCESSOS, JOB_MEMORIA = 0x2, 0x8, 0x100
CEM_NS = 10_000_000  # unidades de 100 ns em um segundo


def _conferir_job(cpu, marcas, tempo, memoria, processos):
    """Compara o que o Windows informa com o pedido: marca e valor de cada um."""
    return {
        "memoria": bool(marcas & JOB_MEMORIA) and memoria == MEMORIA,
        "cpu": bool(marcas & JOB_TEMPO) and tempo == cpu * CEM_NS,
        "processos": bool(marcas & JOB_PROCESSOS) and processos == 1,
    }


def _limites_windows(cpu):
    """Coloca o proprio processo num job object com limites."""
    import ctypes
    from ctypes import wintypes

    class Basico(ctypes.Structure):
        _fields_ = [
            ("PerProcessUserTimeLimit", ctypes.c_int64),
            ("PerJobUserTimeLimit", ctypes.c_int64),
            ("LimitFlags", wintypes.DWORD),
            ("MinimumWorkingSetSize", ctypes.c_size_t),
            ("MaximumWorkingSetSize", ctypes.c_size_t),
            ("ActiveProcessLimit", wintypes.DWORD),
            ("Affinity", ctypes.c_size_t),
            ("PriorityClass", wintypes.DWORD),
            ("SchedulingClass", wintypes.DWORD),
        ]

    class Estendido(ctypes.Structure):
        _fields_ = [
            ("Basico", Basico),
            ("Io", ctypes.c_uint64 * 6),
            ("ProcessMemoryLimit", ctypes.c_size_t),
            ("JobMemoryLimit", ctypes.c_size_t),
            ("PeakProcessMemoryUsed", ctypes.c_size_t),
            ("PeakJobMemoryUsed", ctypes.c_size_t),
        ]

    classe_estendida = 9
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.CreateJobObjectW.restype = wintypes.HANDLE
    k.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
    k.GetCurrentProcess.restype = wintypes.HANDLE
    k.SetInformationJobObject.argtypes = [
        wintypes.HANDLE,
        ctypes.c_int,
        ctypes.c_void_p,
        wintypes.DWORD,
    ]
    k.QueryInformationJobObject.argtypes = [
        wintypes.HANDLE,
        ctypes.c_int,
        ctypes.c_void_p,
        wintypes.DWORD,
        ctypes.c_void_p,
    ]
    k.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]

    job = k.CreateJobObjectW(None, None)
    if not job:
        return {}
    pedido = Estendido()
    pedido.Basico.LimitFlags = JOB_TEMPO | JOB_PROCESSOS | JOB_MEMORIA
    pedido.Basico.PerProcessUserTimeLimit = cpu * CEM_NS
    pedido.Basico.ActiveProcessLimit = 1
    pedido.ProcessMemoryLimit = MEMORIA
    tamanho = ctypes.sizeof(pedido)
    if not k.SetInformationJobObject(
        job, classe_estendida, ctypes.byref(pedido), tamanho
    ):
        return {}
    if not k.AssignProcessToJobObject(job, k.GetCurrentProcess()):
        return {}
    # None: consulta o job em que este processo esta de fato.
    lido = Estendido()
    if not k.QueryInformationJobObject(
        None, classe_estendida, ctypes.byref(lido), tamanho, None
    ):
        return {}
    return _conferir_job(
        cpu,
        lido.Basico.LimitFlags,
        lido.Basico.PerProcessUserTimeLimit,
        lido.ProcessMemoryLimit,
        lido.Basico.ActiveProcessLimit,
    )


def faltantes(cpu, sem_memoria=False, plataforma=None, mod_resource=None):
    """Aplica os limites; devolve as protecoes obrigatorias que faltaram."""
    plataforma = sys.platform if plataforma is None else plataforma
    exigidas = OBRIGATORIAS.get(plataforma)
    if exigidas is None:
        return [f"plataforma {plataforma} sem limites definidos"]
    if plataforma == "win32":
        aplicados = _limites_windows(cpu)
    else:
        aplicados = _limites_posix(cpu, plataforma, mod_resource)
    if sem_memoria and plataforma == "darwin":
        exigidas = tuple(nome for nome in exigidas if nome != "memoria")
    return [nome for nome in exigidas if not aplicados.get(nome)]


def main(argumentos):
    cpu = int(argumentos[0])
    resto = argumentos[1:]
    sem_memoria = resto[:1] == ["--sem-limite-de-memoria"]
    if sem_memoria:
        resto = resto[1:]
    faltam = faltantes(cpu, sem_memoria)
    if faltam:
        print(f"{MARCA} {', '.join(faltam)}", file=sys.stderr, flush=True)
        return CODIGO_RECUSA
    from gurudev import cli

    sys.argv = ["gurudev", *resto]
    cli.main()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
