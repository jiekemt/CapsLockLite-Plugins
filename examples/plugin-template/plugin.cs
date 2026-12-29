// CapsLock Lite plugin repository template.
// Target: .NET Framework 4.8 / C# 5. Compile against CapsLockLite.exe.
using System;
using CapsLockLite;

namespace CapsLockLite.Plugins.Example
{
    public sealed class ExamplePlugin : IPlugin
    {
        public string Id { get { return "com.example.capslocklite.example"; } }
        public string Name { get { return "Example Plugin"; } }
        public string Version { get { return "1.0.0"; } }
        public string Author { get { return "Your Name"; } }
        public string Description { get { return "A minimal CapsLock Lite plugin template."; } }

        public IPluginAction[] CreateActions()
        {
            return new IPluginAction[] { new ExampleAction() };
        }
    }

    internal sealed class ExampleAction : IPluginAction
    {
        public string Id { get { return "hello"; } }
        public string Category { get { return "Example"; } }
        public string Name { get { return "Say hello"; } }
        public string Description { get { return "Shows a short example message."; } }
        public ActionParamKind ParamKind { get { return ActionParamKind.None; } }
        public string DefaultParam { get { return ""; } }
        public bool Repeatable { get { return false; } }

        public void Execute(PluginContext context)
        {
            context.Report("Hello from the CapsLock Lite plugin template.");
        }
    }
}
