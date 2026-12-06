"""Build the real widget tree with an isolated library, then stop the event loop."""
import os
import tempfile
from kivy.clock import Clock
from main import YourLauncherApp

with tempfile.TemporaryDirectory() as folder:
    os.environ['LOCALAPPDATA'] = folder
    app = YourLauncherApp()
    def check(_):
        assert app.root is not None
        assert not app.items
        assert app.load_error is None
        app.edit()
        app.toggle_filter()
        app.stop()
    Clock.schedule_once(check, 1)
    app.run()
