"""
Windows compatibility patch for Agent Lightning (which depends on Gunicorn).
Gunicorn imports Unix-only modules like fcntl, pwd, grp, etc.
This script mocks them so the imports succeed on Windows.
"""
import sys
import types

if sys.platform == "win32":
    # Mock missing Unix modules
    for mod_name in ["fcntl", "pwd", "grp", "resource", "termios"]:
        if mod_name not in sys.modules:
            mock = types.ModuleType(mod_name)
            # Add basic dummy values if accessed
            if mod_name == "fcntl":
                mock.F_GETFL = 3
                mock.F_SETFL = 4
                mock.fcntl = lambda fd, cmd, arg=0: 0
            elif mod_name == "pwd":
                mock.getpwuid = lambda uid: ["dummy", "dummy", 0, 0, "dummy", "dummy", "dummy"]
                mock.getpwnam = lambda name: ["dummy", "dummy", 0, 0, "dummy", "dummy", "dummy"]
            elif mod_name == "grp":
                mock.getgrgid = lambda gid: ["dummy", "dummy", 0, ["dummy"]]
                mock.getgrnam = lambda name: ["dummy", "dummy", 0, ["dummy"]]
            elif mod_name == "resource":
                mock.getrlimit = lambda res: (0, 0)
                mock.setrlimit = lambda res, limits: None
                mock.RLIMIT_NOFILE = 0
            
            sys.modules[mod_name] = mock
