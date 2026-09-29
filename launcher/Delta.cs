// delta - aplicativo nativo para Windows.
//
// Uma janela propria (WinForms) com o delta dentro de um WebView2, o motor do Edge embutido no Windows: nada de
// navegador, icone delta na barra de tarefas, tamanho e posicao lembrados. Por tras, o app sobe o servidor
// (start.ps1, sem janela) e, na primeira vez, roda a instalacao (setup.ps1) numa janela visivel. Fechar o app
// desliga tudo, inclusive o worker do Spark (Java): os processos ficam num Job Object com KILL_ON_JOB_CLOSE.
//
// - links externos (biblioteca, JupyterLab, documentacao) abrem no navegador padrao;
// - uma segunda execucao so traz a janela aberta para a frente;
// - sem o runtime do WebView2, cai para o navegador padrao e a janela vira o botao de desligar.
//
// Compilado por launcher\build.ps1 com o csc.exe do .NET Framework (C# 5) e o SDK do WebView2 (launcher\lib).
using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Net;
using System.Net.Sockets;
using System.Reflection;
using System.Runtime.CompilerServices;
using System.Runtime.InteropServices;
using System.Threading;
using System.Threading.Tasks;
using System.Windows.Forms;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;

internal static class Program
{
    internal static string Root;

    [STAThread]
    private static int Main()
    {
        Root = AppDomain.CurrentDomain.BaseDirectory.TrimEnd('\\');
        bool first;
        var mutex = new Mutex(true, "Local\\delta-desktop-app", out first);
        if (!first)
        {
            SingleInstance.SignalExisting();
            return 0;
        }
        AppDomain.CurrentDomain.AssemblyResolve += ResolveFromLib;
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        Run();
        GC.KeepAlive(mutex);
        return 0;
    }

    // separado de Main: os tipos do WebView2 so sao carregados depois que o AssemblyResolve existe
    [MethodImpl(MethodImplOptions.NoInlining)]
    private static void Run()
    {
        Application.Run(new MainForm());
    }

    private static Assembly ResolveFromLib(object sender, ResolveEventArgs args)
    {
        string name = new AssemblyName(args.Name).Name + ".dll";
        string path = Path.Combine(Root, "launcher", "lib", name);
        return File.Exists(path) ? Assembly.LoadFrom(path) : null;
    }
}

/// Janela principal: splash enquanto o servidor sobe, depois o app no WebView2.
internal sealed class MainForm : Form
{
    private const string AppUrl = "http://127.0.0.1:8000/";
    private readonly WebView2 web = new WebView2();
    private readonly ServerHost server = new ServerHost(Program.Root);
    private readonly WindowPlacement saved;

    public MainForm()
    {
        Text = "delta";
        try { Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath); } catch (Exception) { }
        BackColor = ColorTranslator.FromHtml("#0F1012");
        MinimumSize = new Size(900, 600);
        saved = WindowPlacement.Load(Program.Root);
        saved.ApplyTo(this);
        web.Dock = DockStyle.Fill;
        web.DefaultBackgroundColor = ColorTranslator.FromHtml("#0F1012");
        Controls.Add(web);
        SingleInstance.Listen(this);
    }

    protected override async void OnLoad(EventArgs e)
    {
        base.OnLoad(e);
        try
        {
            CoreWebView2Environment.SetLoaderDllFolderPath(Path.Combine(Program.Root, "launcher", "lib"));
            string profile = Path.Combine(Program.Root, "data", "studio", "webview2");
            var env = await CoreWebView2Environment.CreateAsync(null, profile);
            await web.EnsureCoreWebView2Async(env);
        }
        catch (Exception ex)
        {
            FallbackToBrowser(ex);
            return;
        }
        var core = web.CoreWebView2;
        core.Settings.IsStatusBarEnabled = false;
        core.DocumentTitleChanged += delegate { Text = string.IsNullOrEmpty(core.DocumentTitle) ? "delta" : core.DocumentTitle; };
        core.NewWindowRequested += OnNewWindow;
        core.NavigationStarting += OnNavigationStarting;
        core.ProcessFailed += delegate { if (server.Ready) core.Navigate(AppUrl); };
        core.WebMessageReceived += OnWebMessage;
        await StartServerAndOpen();
    }

    private async Task StartServerAndOpen()
    {
        if (!server.AlreadyRunning() && !server.Installed)
        {
            Splash("Primeira vez: instalando o delta",
                   "A instalação roda na janela do PowerShell que abriu (JDK portátil, Python, Spark, DuckDB). " +
                   "Leva alguns minutos e precisa de internet só desta vez.");
            bool ok = await Task.Run(() => server.Install());
            if (!ok)
            {
                Splash("A instalação não terminou", "Veja as mensagens na janela de instalação e abra o delta de novo.", true);
                return;
            }
        }
        Splash("Abrindo o delta", "Subindo o servidor. O Spark local termina de aquecer em segundo plano.");
        string error = await Task.Run(() => server.StartAndWait(TimeSpan.FromMinutes(5)));
        if (error != null)
        {
            Splash("O delta não conseguiu abrir", error + " Log: " + server.LogPath, true);
            return;
        }
        web.CoreWebView2.Navigate(AppUrl);
    }

    // ponte nativa: a pagina pede "open:data|backups|logs" e o app abre a pasta no Explorer (so essas tres)
    private void OnWebMessage(object sender, CoreWebView2WebMessageReceivedEventArgs e)
    {
        string msg;
        try { msg = e.TryGetWebMessageAsString(); } catch (Exception) { return; }
        string studio = Path.Combine(Program.Root, "data", "studio");
        string target = msg == "open:data" ? studio
            : msg == "open:backups" ? Path.Combine(studio, "backups")
            : msg == "open:logs" ? Path.Combine(studio, "logs") : null;
        if (target == null) return;
        Directory.CreateDirectory(target);
        try { Process.Start("explorer.exe", "\"" + target + "\""); } catch (Exception) { }
    }

    // barra de titulo escura, na cor do app (Windows 10 20H1+ e Windows 11)
    protected override void OnHandleCreated(EventArgs e)
    {
        base.OnHandleCreated(e);
        try
        {
            int on = 1;
            DwmSetWindowAttribute(Handle, 20, ref on, 4);          // DWMWA_USE_IMMERSIVE_DARK_MODE
            int caption = 0x0012100F;                              // #0F1012 em COLORREF (0x00BBGGRR)
            DwmSetWindowAttribute(Handle, 35, ref caption, 4);     // DWMWA_CAPTION_COLOR (Windows 11)
        }
        catch (Exception) { }
    }

    [DllImport("dwmapi.dll")]
    private static extern int DwmSetWindowAttribute(IntPtr hwnd, int attribute, ref int value, int size);

    private static bool IsAppUrl(string uri)
    {
        return uri.StartsWith("http://127.0.0.1:8000", StringComparison.OrdinalIgnoreCase)
            || uri.StartsWith("http://localhost:8000", StringComparison.OrdinalIgnoreCase)
            || uri.StartsWith("data:", StringComparison.OrdinalIgnoreCase)
            || uri.StartsWith("about:", StringComparison.OrdinalIgnoreCase);
    }

    // links com target=_blank: do proprio app abrem nesta janela; externos, no navegador padrao
    private void OnNewWindow(object sender, CoreWebView2NewWindowRequestedEventArgs e)
    {
        e.Handled = true;
        if (IsAppUrl(e.Uri)) web.CoreWebView2.Navigate(e.Uri);
        else OpenExternal(e.Uri);
    }

    private void OnNavigationStarting(object sender, CoreWebView2NavigationStartingEventArgs e)
    {
        if (!IsAppUrl(e.Uri))
        {
            e.Cancel = true;
            OpenExternal(e.Uri);
        }
    }

    private static void OpenExternal(string uri)
    {
        if (!(uri.StartsWith("http://", StringComparison.OrdinalIgnoreCase) || uri.StartsWith("https://", StringComparison.OrdinalIgnoreCase)
              || uri.StartsWith("mailto:", StringComparison.OrdinalIgnoreCase))) return;
        try { Process.Start(new ProcessStartInfo(uri) { UseShellExecute = true }); } catch (Exception) { }
    }

    private void Splash(string title, string message, bool isError = false)
    {
        if (web.CoreWebView2 == null) return;
        string color = isError ? "#F27474" : "#8EA2FF";
        string html = "<!doctype html><html><head><meta charset='utf-8'><style>" +
            "html,body{height:100%;margin:0;background:#0F1012;color:#E6E7EA;font:15px 'Segoe UI',sans-serif}" +
            "body{display:grid;place-items:center}main{max-width:520px;text-align:center;padding:24px}" +
            "h1{font-weight:600;font-size:22px;margin:22px 0 10px}p{color:#9A9DA5;line-height:1.55;margin:0}" +
            ".dots span{display:inline-block;width:7px;height:7px;margin:0 3px;border-radius:50%;background:" + color + ";animation:b 1.2s infinite}" +
            ".dots span:nth-child(2){animation-delay:.2s}.dots span:nth-child(3){animation-delay:.4s}" +
            "@keyframes b{0%,80%,100%{opacity:.25}40%{opacity:1}}</style></head><body><main>" +
            "<svg width='72' height='72' viewBox='0 0 48 48'><rect width='48' height='48' rx='11' fill='#16181B'/>" +
            "<path d='M31.5 9.5C27.5 6 17 7 18 12.5c.8 4.4 14 7.4 14 16.5a8 8 0 1 1-16 0c0-6 5-9 9.5-10.5' fill='none' stroke='" + color +
            "' stroke-width='4.6' stroke-linecap='round' stroke-linejoin='round'/></svg>" +
            "<h1>" + WebUtility.HtmlEncode(title) + "</h1><p>" + WebUtility.HtmlEncode(message) + "</p>" +
            (isError ? "" : "<p class='dots' style='margin-top:18px'><span></span><span></span><span></span></p>") +
            "</main></body></html>";
        web.CoreWebView2.NavigateToString(html);
    }

    // sem WebView2 runtime: abre no navegador e a janela fica como botao de desligar
    private async void FallbackToBrowser(Exception ex)
    {
        Controls.Remove(web);
        var label = new Label
        {
            Dock = DockStyle.Fill, TextAlign = ContentAlignment.MiddleCenter, ForeColor = Color.Gainsboro,
            Font = new Font("Segoe UI", 11f),
            Text = "O WebView2 não está disponível (" + ex.GetType().Name + "), então o delta abriu no navegador.\n\n" +
                   "Feche esta janela para desligar o delta."
        };
        Controls.Add(label);
        if (!server.AlreadyRunning() && !server.Installed) await Task.Run(() => server.Install());
        string error = await Task.Run(() => server.StartAndWait(TimeSpan.FromMinutes(5)));
        if (error == null) OpenExternal("http://localhost:8000");
        else label.Text = "O delta não conseguiu abrir: " + error + "\n\nLog: " + server.LogPath;
    }

    protected override void OnFormClosing(FormClosingEventArgs e)
    {
        saved.CaptureFrom(this);
        saved.Save(Program.Root);
        base.OnFormClosing(e);
    }

    protected override void OnFormClosed(FormClosedEventArgs e)
    {
        server.Stop(); // fecha o job: servidor, JupyterLab e Spark saem junto
        base.OnFormClosed(e);
    }

    internal void BringToFront2()
    {
        if (WindowState == FormWindowState.Minimized) WindowState = FormWindowState.Normal;
        Show();
        Activate();
        TopMost = true;
        TopMost = false;
    }
}

/// Servidor do delta (start.ps1 sem janela) preso a um Job Object: sai junto com o app.
internal sealed class ServerHost
{
    private const string StatusUrl = "http://127.0.0.1:8000/api/status";
    private readonly string root;
    private IntPtr job = IntPtr.Zero;
    private Process process;
    private StreamWriter log;
    internal volatile bool Ready;

    internal ServerHost(string root) { this.root = root; }

    internal bool Installed { get { return File.Exists(Path.Combine(root, ".venv", "Scripts", "python.exe")); } }

    internal string LogPath { get { return Path.Combine(root, "data", "studio", "logs", "desktop.log"); } }

    internal bool AlreadyRunning() { return PortOpen(8000); }

    /// Primeira vez: roda o setup.ps1 numa janela visivel e espera.
    internal bool Install()
    {
        var psi = new ProcessStartInfo("powershell.exe",
            "-NoProfile -ExecutionPolicy Bypass -File \"" + Path.Combine(root, "setup.ps1") + "\"");
        psi.UseShellExecute = true;
        psi.WorkingDirectory = root;
        try { Process.Start(psi).WaitForExit(); } catch (Exception) { return false; }
        return Installed;
    }

    /// Sobe o servidor (se ainda nao estiver no ar) e espera responder.
    /// Retorna null quando pronto, ou a mensagem de erro.
    internal string StartAndWait(TimeSpan timeout)
    {
        if (!AlreadyRunning())
        {
            Directory.CreateDirectory(Path.GetDirectoryName(LogPath));
            log = new StreamWriter(LogPath, false) { AutoFlush = true };
            job = JobObject.CreateKillOnClose();
            var psi = new ProcessStartInfo("powershell.exe",
                "-NoProfile -ExecutionPolicy Bypass -File \"" + Path.Combine(root, "start.ps1") + "\" -NoBrowser");
            psi.UseShellExecute = false;
            psi.CreateNoWindow = true;
            psi.RedirectStandardOutput = true;
            psi.RedirectStandardError = true;
            psi.WorkingDirectory = root;
            try { process = Process.Start(psi); }
            catch (Exception e) { return "não consegui iniciar o PowerShell (" + e.Message + ")."; }
            if (job != IntPtr.Zero) JobObject.Assign(job, process.Handle);
            process.OutputDataReceived += delegate(object s, DataReceivedEventArgs a) { Write(a.Data); };
            process.ErrorDataReceived += delegate(object s, DataReceivedEventArgs a) { Write(a.Data); };
            process.BeginOutputReadLine();
            process.BeginErrorReadLine();
        }
        DateTime deadline = DateTime.Now + timeout;
        while (DateTime.Now < deadline)
        {
            if (Responds()) { Ready = true; return null; }
            if (process != null && process.HasExited) return "o servidor parou ao iniciar.";
            Thread.Sleep(500);
        }
        return "o servidor não respondeu a tempo.";
    }

    internal void Stop()
    {
        if (job != IntPtr.Zero) { JobObject.Close(job); job = IntPtr.Zero; }
    }

    private void Write(string line)
    {
        if (line == null || log == null) return;
        lock (log) { log.WriteLine(line); }
    }

    private static bool Responds()
    {
        try
        {
            var req = (HttpWebRequest)WebRequest.Create(StatusUrl);
            req.Timeout = 5000;
            using (var resp = (HttpWebResponse)req.GetResponse()) return resp.StatusCode == HttpStatusCode.OK;
        }
        catch (Exception) { return false; }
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
        catch (Exception) { return false; }
    }
}

/// Uma instancia so: a segunda execucao sinaliza e a primeira traz a janela para a frente.
internal static class SingleInstance
{
    private const string EventName = "Local\\delta-desktop-activate";

    internal static void SignalExisting()
    {
        try { using (var ev = EventWaitHandle.OpenExisting(EventName)) ev.Set(); } catch (Exception) { }
    }

    internal static void Listen(MainForm form)
    {
        var ev = new EventWaitHandle(false, EventResetMode.AutoReset, EventName);
        var t = new Thread(() =>
        {
            while (ev.WaitOne())
            {
                try { form.BeginInvoke(new Action(form.BringToFront2)); } catch (Exception) { return; }
            }
        });
        t.IsBackground = true;
        t.Start();
    }
}

/// Tamanho e posicao da janela, lembrados entre execucoes (data/studio/desktop-window.txt).
internal sealed class WindowPlacement
{
    private Rectangle bounds = Rectangle.Empty;
    private bool maximized = true;

    private static string PathFor(string root) { return Path.Combine(root, "data", "studio", "desktop-window.txt"); }

    internal static WindowPlacement Load(string root)
    {
        var s = new WindowPlacement();
        try
        {
            string[] p = File.ReadAllText(PathFor(root)).Trim().Split(',');
            s.bounds = new Rectangle(int.Parse(p[0]), int.Parse(p[1]), int.Parse(p[2]), int.Parse(p[3]));
            s.maximized = p[4] == "1";
        }
        catch (Exception) { }
        return s;
    }

    internal void ApplyTo(Form f)
    {
        bool visible = false;
        foreach (Screen sc in Screen.AllScreens) if (sc.WorkingArea.IntersectsWith(bounds)) visible = true;
        if (visible && bounds.Width >= 900 && bounds.Height >= 600 && bounds.X >= 0 && bounds.Y >= 0)
        {
            f.StartPosition = FormStartPosition.Manual;
            f.Bounds = bounds;
        }
        else
        {
            f.StartPosition = FormStartPosition.CenterScreen;
            f.Size = bounds.Width >= 900 && bounds.Height >= 600 ? bounds.Size : new Size(1440, 900);
        }
        if (maximized) f.WindowState = FormWindowState.Maximized;
    }

    internal void CaptureFrom(Form f)
    {
        maximized = f.WindowState == FormWindowState.Maximized;
        bounds = f.WindowState == FormWindowState.Normal ? f.Bounds : f.RestoreBounds;
    }

    internal void Save(string root)
    {
        try
        {
            Directory.CreateDirectory(Path.GetDirectoryName(PathFor(root)));
            File.WriteAllText(PathFor(root), string.Join(",", bounds.X, bounds.Y, bounds.Width, bounds.Height, maximized ? 1 : 0));
        }
        catch (Exception) { }
    }
}

/// Job Object do Windows com KILL_ON_JOB_CLOSE: fechar o handle (ou o app sair) encerra todos os processos do job.
internal static class JobObject
{
    private const int JobObjectExtendedLimitInformation = 9;
    private const uint JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE = 0x2000;

    [StructLayout(LayoutKind.Sequential)]
    private struct BASIC_LIMIT
    {
        public long PerProcessUserTimeLimit, PerJobUserTimeLimit;
        public uint LimitFlags;
        public UIntPtr MinimumWorkingSetSize, MaximumWorkingSetSize;
        public uint ActiveProcessLimit;
        public UIntPtr Affinity;
        public uint PriorityClass, SchedulingClass;
    }

    [StructLayout(LayoutKind.Sequential)]
    private struct IO_COUNTERS
    {
        public ulong ReadOperationCount, WriteOperationCount, OtherOperationCount;
        public ulong ReadTransferCount, WriteTransferCount, OtherTransferCount;
    }

    [StructLayout(LayoutKind.Sequential)]
    private struct EXTENDED_LIMIT
    {
        public BASIC_LIMIT BasicLimitInformation;
        public IO_COUNTERS IoInfo;
        public UIntPtr ProcessMemoryLimit, JobMemoryLimit, PeakProcessMemoryUsed, PeakJobMemoryUsed;
    }

    [DllImport("kernel32.dll", CharSet = CharSet.Unicode)]
    private static extern IntPtr CreateJobObject(IntPtr attributes, string name);

    [DllImport("kernel32.dll")]
    private static extern bool SetInformationJobObject(IntPtr job, int infoClass, IntPtr info, uint length);

    [DllImport("kernel32.dll")]
    private static extern bool AssignProcessToJobObject(IntPtr job, IntPtr process);

    [DllImport("kernel32.dll")]
    private static extern bool CloseHandle(IntPtr handle);

    internal static IntPtr CreateKillOnClose()
    {
        IntPtr job = CreateJobObject(IntPtr.Zero, null);
        if (job == IntPtr.Zero) return IntPtr.Zero;
        var info = new EXTENDED_LIMIT();
        info.BasicLimitInformation.LimitFlags = JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE;
        int size = Marshal.SizeOf(typeof(EXTENDED_LIMIT));
        IntPtr ptr = Marshal.AllocHGlobal(size);
        try
        {
            Marshal.StructureToPtr(info, ptr, false);
            SetInformationJobObject(job, JobObjectExtendedLimitInformation, ptr, (uint)size);
        }
        finally { Marshal.FreeHGlobal(ptr); }
        return job;
    }

    internal static void Assign(IntPtr job, IntPtr process) { AssignProcessToJobObject(job, process); }

    internal static void Close(IntPtr job) { CloseHandle(job); }
}
