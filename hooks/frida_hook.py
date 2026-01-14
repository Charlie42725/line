# FridaHookManager: attach, load script, handle messages
class FridaHookManager:
    def __init__(self, target_process, event_bus):
        self.target_process = target_process
        self.event_bus = event_bus
        self.session = None
        self.script = None

    def on_message(self, message, data):
        if message['type'] == 'send':
            payload = message['payload']
            self.event_bus.put(payload)
        elif message['type'] == 'error':
            print(f"[!] Frida錯誤: {message['description']}")

    def start_hook(self, hook_script):
        import frida
        self.session = frida.attach(self.target_process)
        self.script = self.session.create_script(hook_script)
        self.script.on('message', self.on_message)
        self.script.load()
        print("[+] Frida Hook已啟動")

    def stop_hook(self):
        if self.script:
            self.script.unload()
        if self.session:
            self.session.detach()
