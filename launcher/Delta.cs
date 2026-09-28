// delta - lancador de dois cliques (Windows).
//
// Abre o delta inteiro: na primeira vez roda a instalacao (setup.ps1), depois sobe o app e o JupyterLab
// (start.ps1), espera o servidor responder e abre o navegador. Fechar esta janela (ou Ctrl+C) desliga tudo,
// inclusive o worker do Spark (Java): os processos filhos ficam num Job Object do Windows com
// KILL_ON_JOB_CLOSE, entao nada fica rodando escondido. Se o delta ja estiver aberto, so abre o navegador.
//
// Compilado por launcher\build.ps1 com o csc.exe do .NET Framework que ja vem no Windows (C# 5).
using System;
using System.Diagnostics;
using System.IO;
using System.Net;
using System.Net.Sockets;
using System.Runtime.InteropServices;
using System.Threading;

internal static class Delta
{
    private const string Url = "http://localhost:8000";
    // a checagem usa 127.0.0.1: no Windows, "localhost" tenta IPv6 primeiro e o servidor so escuta em IPv4 (~2 s a mais)
    private const string StatusUrl = "http://127.0.0.1:8000/api/status";
    private const int ReadyTimeoutMinutes = 30; // a primeira vez inclui a instalacao (JDK, Spark, dependencias)

    private static int Main()
    {
        Console.Title = "delta";
        string root = AppDomain.CurrentDomain.BaseDirectory.TrimEnd('\\');
        string start = Path.Combine(root, "start.ps1");
        Banner();

        if (!File.Exists(start))
        {
            return Fail("Nao encontrei o start.ps1 ao lado do Delta.exe. Deixe o Delta.exe na pasta do projeto.");
        }
        if (PortOpen(8000))
        {
            Console.WriteLine("  O delta ja esta aberto. Abrindo o navegador...");
            OpenBrowser();
            Thread.Sleep(2500);
            return 0;
        }
        if (!File.Exists(Path.Combine(root, ".venv\\Scripts\\python.exe")))
        {
            Console.WriteLine("  Primeira vez: vou instalar tudo (JDK portatil, Python, Spark, DuckDB).");
            Console.WriteLine("  Leva alguns minutos e precisa de internet so desta vez.");
            Console.WriteLine();
        }

        IntPtr job = CreateKillOnCloseJob();
        var psi = new ProcessStartInfo("powershell.exe",
            "-NoProfile -ExecutionPolicy Bypass -File \"" + start + "\" -NoBrowser");
        psi.UseShellExecute = false;
        psi.WorkingDirectory = root;
        Process ps;
        try
        {
            ps = Process.Start(psi);
        }
        catch (Exception e)
        {
            return Fail("Nao consegui iniciar o PowerShell: " + e.Message);
        }
        if (job != IntPtr.Zero)
        {
            AssignProcessToJobObject(job, ps.Handle); // o que o start.ps1 abrir (app, Jupyter, Spark) entra no job
        }

        // Ctrl+C: deixa o app encerrar com calma; quando o PowerShell sair, este processo sai e o job fecha.
        Console.CancelKeyPress += delegate(object sender, ConsoleCancelEventArgs e) { e.Cancel = true; };

        var watcher = new Thread(delegate() { WaitAndOpenBrowser(ps); });
        watcher.IsBackground = true;
        watcher.Start();

        ps.WaitForExit();
        if (ps.ExitCode != 0)
        {
            return Fail("O delta parou (codigo " + ps.ExitCode + "). Veja as mensagens acima.");
        }
        return 0;
    }

    private static void Banner()
    {
        Console.ForegroundColor = ConsoleColor.Cyan;
        Console.WriteLine();
        Console.WriteLine("  delta  -  a diferenca entre hoje e a oferta");
        Console.ResetColor();
        Console.WriteLine("  Feche esta janela para desligar o delta.");
        Console.WriteLine();
    }

    private static void WaitAndOpenBrowser(Process ps)
    {
        DateTime deadline = DateTime.Now.AddMinutes(ReadyTimeoutMinutes);
        while (DateTime.Now < deadline && !ps.HasExited)
        {
            if (Ready())
            {
                Console.ForegroundColor = ConsoleColor.Green;
                Console.WriteLine();
                Console.WriteLine("  delta pronto em " + Url + " (o Spark termina de aquecer em segundo plano).");
                Console.ResetColor();
                OpenBrowser();
                return;
            }
            Thread.Sleep(700);
        }
    }

    private static bool Ready()
    {
        try
        {
            var req = (HttpWebRequest)WebRequest.Create(StatusUrl);
            req.Timeout = 5000;
            using (var resp = (HttpWebResponse)req.GetResponse())
            {
                return resp.StatusCode == HttpStatusCode.OK;
            }
        }
        catch (Exception)
        {
            return false;
        }
    }

    private static bool PortOpen(int port)
    {
        try
        {
            using (var client = new TcpClient())
            {
                IAsyncResult r = client.BeginConnect("127.0.0.1", port, null, null);
                bool ok = r.AsyncWaitHandle.WaitOne(300) && client.Connected;
                if (ok) client.EndConnect(r);
                return ok;
            }
        }
        catch (Exception)
        {
            return false;
        }
    }

    private static void OpenBrowser()
    {
        try
        {
            // aberto por este processo (fora do job), para fechar o delta nao fechar o navegador
            Process.Start(new ProcessStartInfo(Url) { UseShellExecute = true });
        }
        catch (Exception)
        {
            Console.WriteLine("  Abra no navegador: " + Url);
        }
    }

    private static int Fail(string message)
    {
        Console.ForegroundColor = ConsoleColor.Red;
        Console.WriteLine();
        Console.WriteLine("  " + message);
        Console.ResetColor();
        Console.WriteLine("  Aperte Enter para fechar.");
        Console.ReadLine();
        return 1;
    }

    // ------------------------------------------------------------------ Job Object (Win32)
    private const int JobObjectExtendedLimitInformation = 9;
    private const uint JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE = 0x2000;

    [StructLayout(LayoutKind.Sequential)]
    private struct JOBOBJECT_BASIC_LIMIT_INFORMATION
    {
        public long PerProcessUserTimeLimit;
        public long PerJobUserTimeLimit;
        public uint LimitFlags;
        public UIntPtr MinimumWorkingSetSize;
        public UIntPtr MaximumWorkingSetSize;
        public uint ActiveProcessLimit;
        public UIntPtr Affinity;
        public uint PriorityClass;
        public uint SchedulingClass;
    }

    [StructLayout(LayoutKind.Sequential)]
    private struct IO_COUNTERS
    {
        public ulong ReadOperationCount, WriteOperationCount, OtherOperationCount;
        public ulong ReadTransferCount, WriteTransferCount, OtherTransferCount;
    }

    [StructLayout(LayoutKind.Sequential)]
    private struct JOBOBJECT_EXTENDED_LIMIT_INFORMATION
    {
        public JOBOBJECT_BASIC_LIMIT_INFORMATION BasicLimitInformation;
        public IO_COUNTERS IoInfo;
        public UIntPtr ProcessMemoryLimit;
        public UIntPtr JobMemoryLimit;
        public UIntPtr PeakProcessMemoryUsed;
        public UIntPtr PeakJobMemoryUsed;
    }

    [DllImport("kernel32.dll", CharSet = CharSet.Unicode)]
    private static extern IntPtr CreateJobObject(IntPtr attributes, string name);

    [DllImport("kernel32.dll")]
    private static extern bool SetInformationJobObject(IntPtr job, int infoClass, IntPtr info, uint length);

    [DllImport("kernel32.dll")]
    private static extern bool AssignProcessToJobObject(IntPtr job, IntPtr process);

    private static IntPtr CreateKillOnCloseJob()
    {
        IntPtr job = CreateJobObject(IntPtr.Zero, null);
        if (job == IntPtr.Zero) return IntPtr.Zero;
        var info = new JOBOBJECT_EXTENDED_LIMIT_INFORMATION();
        info.BasicLimitInformation.LimitFlags = JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE;
        int size = Marshal.SizeOf(typeof(JOBOBJECT_EXTENDED_LIMIT_INFORMATION));
        IntPtr ptr = Marshal.AllocHGlobal(size);
        try
        {
            Marshal.StructureToPtr(info, ptr, false);
            SetInformationJobObject(job, JobObjectExtendedLimitInformation, ptr, (uint)size);
        }
        finally
        {
            Marshal.FreeHGlobal(ptr);
        }
        return job; // o handle fica aberto ate este processo sair; ai o Windows encerra tudo que esta no job
    }
}
