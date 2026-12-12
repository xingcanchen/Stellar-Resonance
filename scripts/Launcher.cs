using System;
using System.Diagnostics;
using System.Windows.Forms;
using System.IO;
class Launcher {
  [STAThread] static void Main() {
    string dir=AppDomain.CurrentDomain.BaseDirectory;
    string rt=Path.Combine(dir,"runtime");
    var start=new ProcessStartInfo(Path.Combine(rt,"python.exe"),"-u main.py");
    start.WorkingDirectory=dir;
    start.CreateNoWindow=true;
    start.UseShellExecute=false;
    start.RedirectStandardError=true;
    start.EnvironmentVariables["PATH"]=rt+";"+Environment.GetEnvironmentVariable("PATH");
    start.EnvironmentVariables["PYTHONUTF8"]="1";
    try {
      using(var process=Process.Start(start)) {
        string errors=process.StandardError.ReadToEnd();
        process.WaitForExit();
        if(process.ExitCode!=0) {
          File.WriteAllText(Path.Combine(dir,"startup.log"),errors);
          MessageBox.Show("Startup failed. See startup.log in the application folder.","Stellar Resonance");
        }
      }
    }catch(Exception ex){MessageBox.Show(ex.Message,"Stellar Resonance");}
  }
}
