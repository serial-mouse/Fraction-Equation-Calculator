# -*- coding: utf-8 -*-
import tkinter as tk
from tkinter import ttk, messagebox
import sympy as sp
import re
import sys
import os
import subprocess
import threading
import requests
import json
import signal
import locale
import time

if sys.platform == 'win32':
    try:
        import ctypes
        windll = ctypes.windll
        windll.kernel32.SetThreadUILanguage(0x0804)
        windll.user32.SetProcessDPIAware()
    except:
        pass

try:
    locale.setlocale(locale.LC_ALL, 'zh_CN.UTF-8')
except:
    try:
        locale.setlocale(locale.LC_ALL, 'Chinese_China.936')
    except:
        try:
            locale.setlocale(locale.LC_ALL, '')
        except:
            pass

try:
    import ctypes
    ctypes.windll.kernel32.SetThreadLocale(0x0804)
except:
    pass

APP_DIR = os.path.dirname(os.path.abspath(__file__))
OLLAMA_DIR = os.path.join(APP_DIR, "ollama")
OLLAMA_MODELS_DIR = os.path.join(OLLAMA_DIR, "models")
CONFIG_FILE = os.path.join(APP_DIR, "config.json")

def get_computer_name():
    try:
        import socket
        return socket.gethostname()
    except:
        return "unknown"

def load_config():
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            pass
    return {}

def save_config(config):
    try:
        with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
            json.dump(config, f, ensure_ascii=False, indent=2)
    except:
        pass

def update_ollama_status(ollama_installed_by_app, model_installed_by_app):
    config = load_config()
    computer_name = get_computer_name()
    if computer_name not in config:
        config[computer_name] = {}
    
    has_ollama = check_ollama_installed()
    has_deepseek = check_deepseek_installed() if has_ollama else False
    has_other_models = check_other_models() if has_ollama else False
    
    config[computer_name]['has_ollama'] = has_ollama
    config[computer_name]['has_deepseek'] = has_deepseek
    config[computer_name]['has_other_models'] = has_other_models
    config[computer_name]['ollama_installed_by_app'] = ollama_installed_by_app
    config[computer_name]['model_installed_by_app'] = model_installed_by_app
    save_config(config)

def get_ollama_status():
    config = load_config()
    computer_name = get_computer_name()
    if computer_name in config:
        return (config[computer_name].get('ollama_installed_by_app', False), 
                config[computer_name].get('model_installed_by_app', False),
                config[computer_name].get('has_ollama', False),
                config[computer_name].get('has_deepseek', False),
                config[computer_name].get('has_other_models', False))
    return False, False, False, False, False

def check_other_models():
    try:
        models_dir = OLLAMA_MODELS_DIR
        if not os.path.exists(models_dir):
            return False
        
        for item in os.listdir(models_dir):
            if item.startswith('deepseek-r1'):
                continue
            if os.path.isdir(os.path.join(models_dir, item)):
                return True
        return False
    except:
        return False

APP_TITLE = "分数_方程计算器"
MAX_INPUT_LINES = 8
MAX_INPUT_CHARS = 200
INIT_WIN_SIZE = "1600x1300"
MIN_WIN_SIZE = (1600, 1300)
FONT_BIG = ("Arial", 16, "bold")
FONT_MID = ("Arial", 14)
FONT_SM = ("Arial", 12)
FONT_TINY = ("Arial", 11, "bold")

# 预编译正则
REG_DOUBLE_SLASH = re.compile(r'([\d\w+\-*/()\[\].]+)//([\d\w+\-*/()\[\].]+)')
REG_VARS = re.compile(r'[a-zA-Z]+')

def validate_regular_input(expr_str):
    allowed_chars = set('0123456789+-*/()[]/. ')
    found_invalid = []
    for char in expr_str:
        if char not in allowed_chars:
            found_invalid.append(char)
    if found_invalid:
        invalid_str = ''.join(set(found_invalid))
        return False, f"错误：包含非法字符 '{invalid_str}'，只支持数字、+-*/、()[]、//、."
    return True, ""

def validate_equation_input(expr_str):
    allowed_chars = set('0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ+-*/()[]/.= ')
    found_invalid = []
    for char in expr_str:
        if char not in allowed_chars:
            found_invalid.append(char)
    if found_invalid:
        invalid_str = ''.join(set(found_invalid))
        return False, f"错误：包含非法字符 '{invalid_str}'，只支持数字、字母变量、+-*/、()[]、//、.、="
    return True, ""

def is_finite_decimal(frac):
    if not frac.is_rational:
        return False
    frac = sp.simplify(frac)
    if frac.is_integer:
        return True
    try:
        denom = frac.as_numer_denom()[1]
        if denom == 1:
            return True
        temp = denom
        for p in [2, 5]:
            while temp % p == 0:
                temp = temp // p
        return temp == 1
    except:
        return False

def format_result(val):
    frac = sp.nsimplify(val, [sp.sqrt(2), sp.sqrt(3), sp.sqrt(5), sp.pi, sp.E])
    
    if frac.is_rational:
        if is_finite_decimal(frac):
            decimal = float(frac)
            decimal_str = str(decimal)
            if '.' in decimal_str:
                integer_part, decimal_part = decimal_str.split('.', 1)
                decimal_part = decimal_part.rstrip('0')
                if decimal_part:
                    decimal_str = integer_part + '.' + decimal_part
                else:
                    decimal_str = integer_part
            return f"{frac}", decimal_str
        else:
            decimal = sp.N(val, 8)
            decimal_str = str(decimal)
            if '.' in decimal_str:
                integer_part, decimal_part = decimal_str.split('.', 1)
                decimal_part = decimal_part.rstrip('0')
                if decimal_part:
                    decimal_str = integer_part + '.' + decimal_part
                else:
                    decimal_str = integer_part
            return f"{frac}", decimal_str + "（为近似值）"
    else:
        decimal = sp.N(val, 8)
        decimal_str = str(decimal)
        if '.' in decimal_str:
            integer_part, decimal_part = decimal_str.split('.', 1)
            decimal_part = decimal_part.rstrip('0')
            if decimal_part:
                decimal_str = integer_part + '.' + decimal_part
            else:
                decimal_str = integer_part
        return None, decimal_str + "（为近似值）"

# ========== Ollama检测和安装 ==========
OLLAMA_EXE_PATH = None

def get_full_path():
    import winreg
    full_path = []
    
    try:
        key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment")
        sys_path, _ = winreg.QueryValueEx(key, "PATH")
        full_path.extend(sys_path.split(';'))
        winreg.CloseKey(key)
    except:
        pass
    
    try:
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Environment")
        user_path, _ = winreg.QueryValueEx(key, "PATH")
        for p in user_path.split(';'):
            p = os.path.expandvars(p)
            if p and p not in full_path:
                full_path.append(p)
        winreg.CloseKey(key)
    except:
        pass
    
    current_path = os.environ.get("PATH", "").split(';')
    for p in current_path:
        if p and p not in full_path:
            full_path.append(p)
    
    return ';'.join(full_path)

def find_ollama_exe():
    global OLLAMA_EXE_PATH
    if OLLAMA_EXE_PATH:
        return OLLAMA_EXE_PATH
    
    full_path_env = get_full_path()
    
    try:
        result = subprocess.run(
            "where ollama",
            shell=True,
            capture_output=True,
            text=True,
            timeout=10,
            env={**os.environ, "PATH": full_path_env}
        )
        if result.returncode == 0 and result.stdout.strip():
            OLLAMA_EXE_PATH = result.stdout.strip().split('\n')[0].strip()
            return OLLAMA_EXE_PATH
    except:
        pass
    
    possible_paths = [
        os.path.expanduser("~\\AppData\\Local\\Programs\\Ollama\\ollama.exe"),
        os.path.expanduser("~\\AppData\\Local\\Programs\\Ollama\\bin\\ollama.exe"),
        "C:\\Program Files\\Ollama\\ollama.exe",
        "C:\\Program Files\\Ollama\\bin\\ollama.exe",
        os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "Ollama", "ollama.exe"),
        os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "Ollama", "bin", "ollama.exe"),
        "D:\\ollama\\ollama.exe",
        "D:\\ollama\\bin\\ollama.exe",
    ]
    
    for path in possible_paths:
        if os.path.exists(path):
            OLLAMA_EXE_PATH = path
            return OLLAMA_EXE_PATH
    
    return None

def check_ollama_installed():
    global OLLAMA_EXE_PATH
    try:
        ollama_path = find_ollama_exe()
        if ollama_path:
            return True
        
        full_path_env = get_full_path()
        result = subprocess.run(
            "ollama list",
            shell=True,
            capture_output=True,
            text=True,
            timeout=30,
            env={**os.environ, "PATH": full_path_env}
        )
        if result.returncode == 0 and result.stdout.strip():
            return True
        
        if "deepseek" in result.stdout.lower() or "name" in result.stdout.lower():
            return True
            
        return False
    except:
        return False

def check_deepseek_installed():
    try:
        full_path_env = get_full_path()
        ollama_path = find_ollama_exe()
        if ollama_path:
            cmd = f'"{ollama_path}" list'
            result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=30)
        else:
            result = subprocess.run(
                "ollama list",
                shell=True,
                capture_output=True,
                text=True,
                timeout=30,
                env={**os.environ, "PATH": full_path_env}
            )
        
        output = result.stdout.lower()
        return "deepseek-r1" in output
    except:
        return False

def start_ollama_service():
    try:
        if check_ollama_running():
            return True
        
        full_path_env = get_full_path()
        
        try:
            subprocess.Popen(
                "ollama serve",
                shell=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                env={**os.environ, "PATH": full_path_env},
                creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0
            )
            time.sleep(2)
            return check_ollama_running()
        except:
            return False
    except:
        return False

def check_ollama_running():
    try:
        full_path_env = get_full_path()
        result = subprocess.run(
            "ollama list",
            shell=True,
            capture_output=True,
            text=True,
            timeout=5,
            env={**os.environ, "PATH": full_path_env}
        )
        return result.returncode == 0
    except:
        return False

def call_ollama_ai(prompt, stream_callback=None):
    import threading
    import queue
    
    try:
        full_path_env = get_full_path()
        ollama_path = find_ollama_exe()
        if ollama_path:
            cmd = f'"{ollama_path}" run deepseek-r1:1.5b'
        else:
            cmd = "ollama run deepseek-r1:1.5b"
        
        ai_env = {
            **os.environ,
            "PATH": full_path_env,
            "OLLAMA_MODELS": OLLAMA_MODELS_DIR,
            "OLLAMA_HOME": OLLAMA_DIR
        }
        
        process = subprocess.Popen(
            cmd,
            shell=True,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding='utf-8',
            errors='ignore',
            env=ai_env,
            bufsize=1
        )
        
        try:
            process.stdin.write(prompt + "\n")
            process.stdin.flush()
            process.stdin.close()
        except:
            pass
        
        output_queue = queue.Queue()
        
        def read_output():
            try:
                for line in iter(process.stdout.readline, ''):
                    if line:
                        output_queue.put(line)
            except:
                pass
            finally:
                output_queue.put(None)
        
        reader_thread = threading.Thread(target=read_output, daemon=True)
        reader_thread.start()
        
        full_output = ""
        in_thinking = False
        
        while True:
            try:
                line = output_queue.get(timeout=0.5)
                if line is None:
                    break
                
                if "Thinking..." in line or "thinking..." in line:
                    in_thinking = True
                    continue
                
                if in_thinking and line.strip() and not line.strip().startswith(("首先", "接下来", "我知道", "为了", "步骤", "结论", "最终", "步骤1", "步骤2", "步骤3", "步骤4", "步骤5", "解析", "计算", "结果", "分数", "小数")):
                    in_thinking = False
                
                if not in_thinking:
                    full_output += line
                    if stream_callback and line:
                        stream_callback(line)
            except queue.Empty:
                if process.poll() is not None:
                    break
                continue
            except Exception as e:
                break
        
        try:
            process.wait()
        except:
            pass
        
        if full_output.strip():
            return full_output.strip()
        else:
            return "ERROR: AI解答失败，无输出内容"
    except Exception as e:
        return f"ERROR: AI解答失败 - {str(e)}"

# ========== 高DPI适配 ==========
def fix_high_dpi():
    if sys.platform == "win32":
        try:
            from ctypes import windll
            windll.shcore.SetProcessDpiAwareness(1)
            windll.user32.SetProcessDPIAware()
        except Exception as e:
            print(f"高DPI适配：{e}")
fix_high_dpi()

class RestrictedTextBox(tk.Text):
    def __init__(self, parent, placeholder="", calc_callback=None, is_equation=False, auto_calc=True, *args, **kwargs):
        if 'height' not in kwargs:
            kwargs['height'] = 12
        super().__init__(parent, *args, **kwargs)
        self.parent = parent
        self.calc_callback = calc_callback
        self.is_equation = is_equation
        self.auto_calc = auto_calc
        self.width_adapted = True
        self.configure(
            wrap=tk.WORD, font=FONT_MID, relief=tk.SOLID,
            borderwidth=2, padx=8, pady=8, undo=True, bg="white",
            highlightthickness=0, state=tk.NORMAL
        )
        self.placeholder = placeholder
        self.last_content = ""
        self.after_calc_id = None
        self.locked = False

        self._set_placeholder()
        self.bind("<FocusIn>", self._clear_placeholder)
        self.bind("<FocusOut>", self._set_placeholder)
        self.bind("<Key>", self._prevent_overflow)
        self.bind("<KeyRelease>", self._on_change)
        self.bind("<Return>", lambda e: self._trigger_calc() or "break")

    def _set_placeholder(self, event=None):
        if not self.get("1.0", tk.END).strip():
            self.insert("1.0", self.placeholder)
            self.config(fg="#999999")

    def _clear_placeholder(self, event=None):
        if self.get("1.0", tk.END).strip() == self.placeholder:
            self.delete("1.0", tk.END)
            self.config(fg="#000000")

    def _trigger_calc(self):
        if self.calc_callback and not self.locked:
            self.calc_callback()

    def _prevent_overflow(self, event):
        if event.keysym in ["BackSpace", "Delete", "Left", "Right", "Up", "Down", "Tab", "Control"]:
            self.locked = False
            return
        content = self.get("1.0", tk.END)
        char_count = len(content) - 1
        if char_count >= MAX_INPUT_CHARS:
            self.locked = True
            self.bell()
            return "break"
        self.locked = False

    def _on_change(self, event):
        if self.locked or event.keysym in ["Shift_L", "Shift_R", "Caps_Lock"]:
            return
        if self.after_calc_id:
            self.after_cancel(self.after_calc_id)
        self.last_content = self.get_calc_text()
        if self.auto_calc:
            self.after_calc_id = self.after(500, self._auto_calc)

    def _auto_calc(self):
        current = self.get_calc_text()
        if current == self.last_content and current:
            self._trigger_calc()
        self.after_calc_id = None

    def get_calc_text(self):
        raw = self.get("1.0", tk.END).strip()
        if raw == self.placeholder or not raw:
            return ""
        calc_text = raw.replace("\n", "").replace(" ", "")
        calc_text = calc_text.replace("×", "*").replace("÷", "/").replace("＝", "=")
        calc_text = calc_text.replace("（", "(").replace("）", ")").replace("[", "(").replace("]", ")")
        calc_text = REG_DOUBLE_SLASH.sub(r'(\1)/(\2)', calc_text)
        return calc_text

class CalculatorApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP_TITLE)
        self.geometry(INIT_WIN_SIZE)
        self.minsize(*MIN_WIN_SIZE)
        self.resizable(False, False)
        self.configure(bg="white")

        self.update_idletasks()
        screen_w = self.winfo_screenwidth()
        screen_h = self.winfo_screenheight()
        win_w, win_h = 1600, 1000
        x = max(0, (screen_w - win_w) // 2)
        y = max(0, (screen_h - win_h) // 2)
        self.geometry(f"{win_w}x{win_h}+{x}+{y}")

        self.current_mode = ""
        self.ai_install_in_progress = False
        self.ai_install_process = None
        self.ai_ready = False
        self.ai_process = None
        self.ai_cancelled = False
        self.regular_result_saved = ""
        self.equation_result_saved = ""
        self.regular_input_saved = ""
        self.equation_inputs_saved = []
        
        self._check_ai_status()
        self._create_menu()
        self._create_panels()
        self.switch_mode("regular")

    def _check_ai_status(self):
        has_ollama = check_ollama_installed()
        has_deepseek = check_deepseek_installed() if has_ollama else False
        
        ollama_installed_by_app, model_installed_by_app, config_has_ollama, config_has_deepseek, config_has_other_models = get_ollama_status()
        
        if has_ollama and has_deepseek:
            if not ollama_installed_by_app and not model_installed_by_app:
                update_ollama_status(False, False)
            elif ollama_installed_by_app or model_installed_by_app:
                pass
        elif has_ollama and not has_deepseek:
            if ollama_installed_by_app:
                pass
            elif config_has_other_models:
                update_ollama_status(False, False)
            else:
                update_ollama_status(False, False)
        elif not has_ollama:
            if ollama_installed_by_app or model_installed_by_app:
                pass
            else:
                pass
        
        self.ai_ready = has_ollama and has_deepseek

    def _create_menu(self):
        menu_frame = tk.Frame(self, bg="white", height=60)
        menu_frame.pack(side=tk.TOP, fill=tk.X, pady=10)
        menu_frame.pack_propagate(False)
        center = tk.Frame(menu_frame, bg="white")
        center.pack(anchor=tk.CENTER, pady=10)

        btn_style = {"font": ("Arial", 16, "bold"), "width": 8, "bd": 0, "pady": 5, "relief": tk.FLAT}
        self.btn_reg = tk.Button(center, text="分数计算", command=lambda: self.switch_mode("regular"),
                                 bg="#0078d7", fg="white", **btn_style)
        self.btn_reg.pack(side=tk.LEFT, padx=20)
        self.btn_eq = tk.Button(center, text="方程求解", command=lambda: self.switch_mode("equation"),
                                bg="white", fg="#333333", **btn_style)
        self.btn_eq.pack(side=tk.LEFT, padx=20)

    def _create_panels(self):
        self.panel_container = tk.Frame(self, bg="white")
        self.panel_container.pack(fill=tk.BOTH, expand=True, padx=25, pady=10)
    
    def _on_ai_checkbox_change(self, is_equation=False):
        if is_equation:
            var = self.ai_equation_var
        else:
            var = self.ai_regular_var
        
        if var.get():
            if self.ai_ready:
                return
            self._start_ai_install(is_equation)
        else:
            self.ai_cancelled = True
    
    def _start_ai_install(self, is_equation=False):
        has_ollama = check_ollama_installed()
        has_deepseek = check_deepseek_installed() if has_ollama else False
        
        if not has_ollama:
            msg = "这需要在本程序所在目录安装ollama+deepseek-r1:1.5b，预计占用2GB空间。\n是否安装？"
            if messagebox.askyesno("安装Ollama", msg):
                self._install_ollama_and_model(is_equation)
            else:
                if is_equation:
                    self.ai_equation_var.set(False)
                else:
                    self.ai_regular_var.set(False)
        elif not has_deepseek:
            msg = "这需要在您安装的ollama中安装deepseek-r1:1.5b，预计多占用1.5GB空间。\n是否安装？"
            if messagebox.askyesno("安装模型", msg):
                self._install_model_only(is_equation)
            else:
                if is_equation:
                    self.ai_equation_var.set(False)
                else:
                    self.ai_regular_var.set(False)
    
    def _install_ollama_and_model(self, is_equation=False):
        self.ai_install_in_progress = True
        self._show_install_progress(is_equation)
        
        def install_thread():
            try:
                ollama_setup = os.path.join(APP_DIR, "OllamaSetup.exe")
                
                if os.path.exists(ollama_setup):
                    self._update_install_progress("发现本地OllamaSetup.exe，正在安装...")
                else:
                    self._update_install_progress("本地无OllamaSetup.exe，正在从官网下载...")
                    try:
                        self._download_ollama_setup()
                    except Exception as e:
                        self._install_failed(f"下载OllamaSetup.exe失败：{str(e)}\n请手动下载后放入程序目录。", is_equation)
                        return
                
                if not os.path.exists(ollama_setup):
                    self._install_failed("OllamaSetup.exe不存在，无法安装。", is_equation)
                    return
                
                self._update_install_progress("正在安装Ollama...")
                install_cmd = f'"{ollama_setup}" /dir="{OLLAMA_DIR}"'
                process = subprocess.Popen(install_cmd, shell=True)
                self.ai_install_process = process
                process.wait()
                
                if process.returncode != 0:
                    self._install_failed("Ollama安装失败，请检查安装程序是否正常。", is_equation)
                    return
                
                self._update_install_progress("正在安装deepseek-r1:1.5b模型...")
                full_path_env = get_full_path()
                install_env = {
                    **os.environ,
                    "PATH": full_path_env,
                    "OLLAMA_MODELS": OLLAMA_MODELS_DIR,
                    "OLLAMA_HOME": OLLAMA_DIR
                }
                model_process = subprocess.Popen(
                    "ollama pull deepseek-r1:1.5b",
                    shell=True,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    encoding='utf-8',
                    errors='ignore',
                    env=install_env
                )
                self.ai_install_process = model_process
                
                while True:
                    line = model_process.stdout.readline()
                    if not line:
                        break
                    self._update_install_progress(f"安装模型中: {line.strip()[:50]}")
                
                model_process.wait()
                
                if model_process.returncode == 0:
                    self._install_success(is_equation)
                else:
                    self._install_failed("模型安装失败", is_equation)
                    
            except Exception as e:
                self._install_failed(str(e), is_equation)
        
        threading.Thread(target=install_thread, daemon=True).start()
    
    def _install_model_only(self, is_equation=False):
        self.ai_install_in_progress = True
        self._show_install_progress(is_equation)
        
        def install_thread():
            try:
                self._update_install_progress("正在安装deepseek-r1:1.5b模型...")
                full_path_env = get_full_path()
                install_env = {
                    **os.environ,
                    "PATH": full_path_env,
                    "OLLAMA_MODELS": OLLAMA_MODELS_DIR,
                    "OLLAMA_HOME": OLLAMA_DIR
                }
                process = subprocess.Popen(
                    "ollama pull deepseek-r1:1.5b",
                    shell=True,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    encoding='utf-8',
                    errors='ignore',
                    env=install_env
                )
                self.ai_install_process = process
                
                while True:
                    line = process.stdout.readline()
                    if not line:
                        break
                    self._update_install_progress(f"安装模型中: {line.strip()[:50]}")
                
                process.wait()
                
                if process.returncode == 0:
                    self._install_success(is_equation)
                    update_ollama_status(False, True)
                else:
                    self._install_failed("模型安装失败", is_equation)
                    
            except Exception as e:
                self._install_failed(str(e), is_equation)
        
        threading.Thread(target=install_thread, daemon=True).start()
    
    def _download_ollama_setup(self):
        url = "https://ollama.com/download/OllamaSetup.exe"
        response = requests.get(url, stream=True)
        ollama_setup = os.path.join(APP_DIR, "OllamaSetup.exe")
        with open(ollama_setup, "wb") as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)
    
    def _show_install_progress(self, is_equation=False):
        self.ai_reg_progress_label.config(text="准备安装...")
        self.ai_reg_stop_btn.pack(side=tk.LEFT, padx=5)
        if hasattr(self, 'ai_eq_progress_label'):
            self.ai_eq_progress_label.config(text="准备安装...")
        if hasattr(self, 'ai_eq_stop_btn'):
            self.ai_eq_stop_btn.pack(side=tk.LEFT, padx=5)
    
    def _update_install_progress(self, text):
        self.after(0, lambda t=text: self.ai_reg_progress_label.config(text=t))
        if hasattr(self, 'ai_eq_progress_label'):
            self.after(0, lambda t=text: self.ai_eq_progress_label.config(text=t))
    
    def _install_success(self, is_equation=False):
        self.ai_install_in_progress = False
        self.ai_ready = True
        self.after(0, lambda: self.ai_reg_progress_label.config(text="安装完成！"))
        if hasattr(self, 'ai_eq_progress_label'):
            self.after(0, lambda: self.ai_eq_progress_label.config(text="安装完成！"))
        self.after(0, lambda: self.ai_reg_stop_btn.pack_forget())
        if hasattr(self, 'ai_eq_stop_btn'):
            self.after(0, lambda: self.ai_eq_stop_btn.pack_forget())
        self.after(0, lambda: messagebox.showinfo("安装完成", "AI模型安装成功！现在可以使用本地AI解答功能。"))
        update_ollama_status(True, True)
    
    def _install_failed(self, error, is_equation=False):
        self.ai_install_in_progress = False
        self.after(0, lambda: self.ai_reg_progress_label.config(text="安装失败"))
        if hasattr(self, 'ai_eq_progress_label'):
            self.after(0, lambda: self.ai_eq_progress_label.config(text="安装失败"))
        self.after(0, lambda: self.ai_reg_stop_btn.pack_forget())
        if hasattr(self, 'ai_eq_stop_btn'):
            self.after(0, lambda: self.ai_eq_stop_btn.pack_forget())
        self.after(0, lambda: self.ai_regular_var.set(False))
        if hasattr(self, 'ai_equation_var'):
            self.after(0, lambda: self.ai_equation_var.set(False))
        self.after(0, lambda e=error: messagebox.showerror("安装失败", f"安装过程中出错：{e}"))
    
    def _stop_install(self):
        self.ai_install_in_progress = False
        
        if self.ai_install_process:
            try:
                self.ai_install_process.terminate()
            except:
                pass
            try:
                self.ai_install_process.kill()
            except:
                pass
        
        try:
            subprocess.run("taskkill /F /IM OllamaSetup.exe /T", shell=True, capture_output=True, timeout=5)
        except:
            pass
        try:
            subprocess.run("taskkill /F /IM ollama.exe /T", shell=True, capture_output=True, timeout=5)
        except:
            pass
        try:
            subprocess.run("taskkill /F /IM \"ollama app.exe\" /T", shell=True, capture_output=True, timeout=5)
        except:
            pass
        
        self.after(0, self._update_stop_ui)
    
    def _update_stop_ui(self):
        try:
            self.ai_reg_progress_label.config(text="安装已取消")
            self.ai_reg_stop_btn.pack_forget()
        except:
            pass
        try:
            if hasattr(self, 'ai_eq_progress_label'):
                self.ai_eq_progress_label.config(text="安装已取消")
            if hasattr(self, 'ai_eq_stop_btn'):
                self.ai_eq_stop_btn.pack_forget()
        except:
            pass
        try:
            if hasattr(self, 'ai_regular_var'):
                self.ai_regular_var.set(False)
            if hasattr(self, 'ai_equation_var'):
                self.ai_equation_var.set(False)
        except:
            pass

    def switch_mode(self, mode):
        if mode == self.current_mode:
            return
        
        self.current_mode = mode
        if hasattr(self, 'regular_panel'):
            self.regular_panel.pack_forget()
        if hasattr(self, 'equation_panel'):
            self.equation_panel.pack_forget()
        
        if mode == "regular":
            self.btn_reg.config(bg="#0078d7", fg="white")
            self.btn_eq.config(bg="white", fg="#333333")
            self._create_regular_panel()
            self.regular_panel.pack(fill=tk.BOTH, expand=True)
        else:
            self.btn_eq.config(bg="#0078d7", fg="white")
            self.btn_reg.config(bg="white", fg="#333333")
            self._create_equation_panel()
            self.equation_panel.pack(fill=tk.BOTH, expand=True)

    def _create_regular_panel(self):
        self.regular_panel = tk.Frame(self.panel_container, bg="white")
        
        top_bar = tk.Frame(self.regular_panel, bg="white")
        top_bar.pack(fill=tk.X, padx=15, pady=(0, 10))
        
        ai_frame = tk.Frame(top_bar, bg="white")
        ai_frame.pack(side=tk.LEFT)
        
        self.ai_reg_progress_label = tk.Label(ai_frame, text="", font=FONT_SM, bg="white", fg="#e63946")
        self.ai_reg_progress_label.pack(anchor=tk.W)
        
        ai_cb_frame = tk.Frame(ai_frame, bg="white")
        ai_cb_frame.pack(anchor=tk.W)
        
        self.ai_regular_var = tk.BooleanVar(value=False)
        ai_cb = tk.Checkbutton(ai_cb_frame, variable=self.ai_regular_var,
                               text="启用本地AI解答", font=FONT_SM,
                               bg="white", fg="#2e8b57", selectcolor="white",
                               activebackground="white", activeforeground="#2e8b57",
                               command=lambda: self._on_ai_checkbox_change(False))
        ai_cb.pack(side=tk.LEFT)
        
        self.ai_reg_stop_btn = tk.Button(ai_cb_frame, text="终止安装", font=FONT_SM,
                                         bg="#e63946", fg="white", bd=0, padx=10,
                                         command=self._stop_install)
        
        tip = tk.Label(self.regular_panel, text="输入说明：/=分数  //=除号  支持()/[]括号（例：[1/2+3/4]//5/6、2//(1/2//1/2)+1）",
                       font=FONT_SM, bg="white", fg="#0078d7")
        tip.pack(anchor=tk.CENTER, pady=(0, 15))
        self.regular_text = RestrictedTextBox(
            self.regular_panel,
            placeholder="请输入分数/四则运算算式（按回车计算）",
            calc_callback=self._calc_regular,
            auto_calc=False
        )
        self.regular_text.pack(fill=tk.X, padx=15, pady=(0, 15))
        
        res_frame = tk.Frame(self.regular_panel, bg="white")
        res_frame.pack(fill=tk.BOTH, expand=True, padx=15, pady=10)
        
        res_scroll = ttk.Scrollbar(res_frame, orient=tk.VERTICAL)
        self.res_reg = tk.Text(res_frame, font=FONT_MID, bg="white", fg="#0078d7",
                               wrap=tk.WORD, relief=tk.FLAT, padx=10, pady=10,
                               yscrollcommand=res_scroll.set, state=tk.DISABLED, height=6)
        res_scroll.config(command=self.res_reg.yview)
        self.res_reg.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        res_scroll.pack(side=tk.RIGHT, fill=tk.Y, padx=(5, 0))
        
        def on_mousewheel(event):
            self.res_reg.yview_scroll(int(-1*(event.delta/120)), "units")
        self.res_reg.bind("<MouseWheel>", on_mousewheel)
        
        self._update_res_reg("请输入合法算式，按回车计算分数和小数结果\n示例：1/2//1/2、[2//(1/2//1/2)]+1", "#0078d7")

    def _update_res_reg(self, text, fg_color="#0078d7"):
        self.res_reg.config(state=tk.NORMAL)
        self.res_reg.delete("1.0", tk.END)
        self.res_reg.insert("1.0", text.rstrip())
        self.res_reg.config(fg=fg_color, state=tk.DISABLED)
        self.res_reg.see(tk.END)

    def _generate_regular_steps(self, expr_str, expr, frac_result, num_result, is_rational):
        if self.ai_ready and self.ai_regular_var.get():
            return self._call_ai_for_regular(expr_str, frac_result, num_result, is_rational)
        
        steps = f"【解答过程】\n\n"
        steps += f"原式：{expr_str}\n\n"
        
        steps += f"步骤1：解析算式\n"
        steps += f"  将算式 '{expr_str}' 转换为数学表达式进行计算。\n\n"
        
        if is_rational:
            steps += f"步骤2：计算分数结果\n"
            steps += f"  对表达式进行化简，得到分数结果：{frac_result}\n\n"
            steps += f"步骤3：计算小数结果\n"
            if is_finite_decimal(frac_result):
                steps += f"  将分数结果转换为小数：{num_result}\n\n"
                steps += f"结论：该分数可化为有限小数。\n"
                steps += f"\n最终结果：\n"
                steps += f"  分数结果：{frac_result}\n"
                steps += f"  小数结果：{num_result}\n"
            else:
                steps += f"  将分数结果转换为小数：{num_result}\n\n"
                steps += f"结论：该分数为无限循环小数，小数结果为近似值。\n"
                steps += f"\n最终结果：\n"
                steps += f"  分数结果：{frac_result}\n"
                steps += f"  小数结果：{num_result}（为近似值）\n"
        else:
            steps += f"步骤2：计算数值结果\n"
            steps += f"  该表达式结果为无理数或无法化为简单分数。\n"
            steps += f"  数值结果：{num_result}\n\n"
            steps += f"结论：结果为近似值。\n"
            steps += f"\n最终结果：\n"
            steps += f"  计算结果：{num_result}（为近似值）\n"
        
        return steps

    def _call_ai_for_regular(self, expr_str, frac_result, num_result, is_rational):
        prompt = """你是一个数学计算器助手.请务必使用简体中文(不得使用繁体字)解答以下算式,给出详细的解答过程.

算式编写规则:
- / 表示分数,如 1/2 表示二分之一
- // 表示除号,如 6//2 表示6除以2
- () 和 [] 都表示括号

算式:{}

计算结果:
- 分数结果:{}
- 小数结果:{}

请给出详细的解答过程,包括:
1. 解析算式
2. 计算步骤
3. 最终结果(分数和小数)

重要格式要求:
- 必须使用简体中文,禁止使用繁体字
- 不要使用LaTeX格式(如$\\boxed{{}}$、$\\frac{{}}{{}}$等)
- 使用普通文本格式输出,如"分数结果:1/2"、"小数结果:0.5"
- 不要自己假设没有提供的其他方程,只能根据提供的方程解答
- 最终结果必须严格按照以下格式输出(不要使用花括号):
  原式:{}
  分数结果:{}
  小数结果:{}(为近似值)
  (注意:如果小数是精确值,如0.5、0.25、0.75等,不要加"(为近似值)";如果是无限循环小数,如0.33333333、0.66666666等,必须加"(为近似值)")
- 不要输出"Thinking..."、"思考中"等内容
- 不要输出多余的解释性文字,直接给出计算过程和结果
- 最终结果部分必须以"原式:"开头,然后是"分数结果:"和"小数结果:""".format(expr_str, frac_result, num_result, expr_str, frac_result, num_result)
        
        result = call_ollama_ai(prompt)
        if result:
            if result.startswith("ERROR:"):
                return f"AI解答失败：\n\n{result}\n\n显示基础解答：\n\n原式：{expr_str}\n分数结果：{frac_result}\n小数结果：{num_result}"
            result = self._clean_ai_output(result)
            return f"【AI解答过程】\n\n{result}\n\n此内容由AI生成，仅供参考，请仔细核对"
        else:
            return f"AI解答失败，显示基础解答：\n\n原式：{expr_str}\n分数结果：{frac_result}\n小数结果：{num_result}"

    def _clean_ai_output(self, text):
        import re
        
        ansi_escape = re.compile(r'\x1b\[[^a-zA-Z]*[a-zA-Z]')
        text = ansi_escape.sub('', text)
        
        text = text.replace('$', '')
        
        text = re.sub(r'\\frac\{([^}]+)\}\{([^}]+)\}', r'\1/\2', text)
        text = re.sub(r'\\boxed\{([^}]+)\}', r'\1', text)
        text = re.sub(r'\\[a-zA-Z]+\{([^}]*)\}', r'\1', text)
        text = re.sub(r'(\d+)\{(\d+)\}', r'\1/\2', text)
        text = re.sub(r'([a-zA-Z]+)\{(\d+)\}', r'\1/\2', text)
        text = re.sub(r'(\d+)\{([a-zA-Z]+)\}', r'\1/\2', text)
        text = text.replace('\\,', '')
        text = text.replace('\\\\', '')
        text = text.replace('\\(', '').replace('\\)', '')
        text = text.replace('\\[', '').replace('\\]', '')
        text = text.replace('\\ldots', '...')
        text = text.replace('\\cdots', '...')
        text = text.replace('\\dots', '...')
        text = text.replace('\\cdot', '·')
        text = text.replace('\\times', '×')
        text = text.replace('\\div', '÷')
        text = text.replace('\\neq', '≠')
        text = text.replace('\\leq', '≤')
        text = text.replace('\\geq', '≥')
        text = text.replace('\\approx', '≈')
        text = text.replace('\\infty', '∞')
        text = text.replace('\\sqrt', '√')
        text = text.replace('\\pm', '±')
        text = text.replace('\\mp', '∓')
        text = text.replace('\\sum', '∑')
        text = text.replace('\\prod', '∏')
        text = text.replace('\\int', '∫')
        text = re.sub(r'\\[a-zA-Z]+', '', text)
        
        def clean_decimal(match):
            num_str = match.group(0)
            if '.' in num_str:
                integer_part, decimal_part = num_str.split('.', 1)
                decimal_part = decimal_part.rstrip('0')
                if decimal_part:
                    return integer_part + '.' + decimal_part
                else:
                    return integer_part
            return num_str
        
        text = re.sub(r'\d+\.\d+', clean_decimal, text)
        
        text = self._to_simplified_chinese(text)
        return text

    def _to_simplified_chinese(self, text):
        traditional_to_simplified = {
            '計算': '计算', '結果': '结果', '過程': '过程', '題': '题', '為': '为',
            '這': '这', '們': '们', '時': '时', '說': '说', '對': '对',
            '與': '与', '來': '来', '國': '国', '會': '会', '進': '进',
            '開': '开', '關': '关', '無': '无', '數': '数', '學': '学',
            '問': '问', '題': '题', '解': '解', '答': '答', '步': '步',
            '驟': '骤', '析': '析', '認': '认', '識': '识', '建': '建',
            '立': '立', '組': '组', '最': '最', '終': '终', '分': '分',
            '小': '小', '變': '变', '換': '换', '簡': '简', '單': '单',
            '複': '复', '雜': '杂', '實': '实', '際': '际', '應': '应',
            '該': '该', '現': '现', '則': '则', '規': '规', '則': '则',
            '進': '进', '行': '行', '運': '运', '算': '算', '表': '表',
            '達': '达', '式': '式', '值': '值', '約': '约', '等': '等',
            '於': '于', '兩': '两', '個': '个', '種': '种', '類': '类',
            '型': '型', '別': '别', '特': '特', '點': '点', '範': '范',
            '圍': '围', '內': '内', '外': '外', '上': '上', '下': '下',
            '左': '左', '右': '右', '前': '前', '後': '后', '中': '中',
            '間': '间', '裡': '里', '面': '面', '邊': '边', '處': '处',
            '所': '所', '以': '以', '因': '因', '此': '此', '但': '但',
            '是': '是', '否': '否', '當': '当', '將': '将', '從': '从',
            '到': '到', '由': '由', '又': '又', '還': '还', '也': '也',
            '都': '都', '就': '就', '才': '才', '只': '只', '要': '要',
            '能': '能', '可': '可', '得': '得', '使': '使', '被': '被',
            '把': '把', '給': '给', '讓': '让', '叫': '叫', '做': '做',
            '成': '成', '為': '为', '之': '之', '者': '者', '的': '的',
            '地': '地', '得': '得', '了': '了', '著': '着', '過': '过',
            '去': '去', '來': '来', '起': '起', '開': '开', '始': '始',
            '結': '结', '束': '束', '完': '完', '畢': '毕', '續': '续',
            '繼': '继', '續': '续', '停': '停', '止': '止', '暫': '暂',
            '時': '时', '先': '先', '再': '再', '然': '然', '後': '后',
            '最': '最', '後': '后', '初': '初', '始': '始', '末': '末',
            '終': '终', '極': '极', '限': '限', '無': '无', '窮': '穷',
            '盡': '尽', '全': '全', '部': '部', '分': '分', '整': '整',
            '體': '体', '總': '总', '共': '共', '計': '计', '算': '算',
            '求': '求', '解': '解', '證': '证', '明': '明', '設': '设',
            '定': '定', '義': '义', '理': '理', '論': '论', '法': '法',
            '則': '则', '律': '律', '規': '规', '矩': '矩', '圓': '圆',
            '方': '方', '長': '长', '短': '短', '寬': '宽', '窄': '窄',
            '高': '高', '低': '低', '大': '大', '小': '小', '多': '多',
            '少': '少', '增': '增', '減': '减', '加': '加', '乘': '乘',
            '除': '除', '餘': '余', '倍': '倍', '率': '率', '比': '比',
            '例': '例', '例': '例', '如': '如', '若': '若', '則': '则',
            '即': '即', '便': '便', '於': '于', '關': '关', '係': '系',
            '聯': '联', '結': '结', '合': '合', '併': '并', '交': '交',
            '集': '集', '差': '差', '積': '积', '商': '商', '幂': '幂',
            '根': '根', '號': '号', '碼': '码', '字': '字', '元': '元',
            '素': '素', '項': '项', '列': '列', '行': '行', '陣': '阵',
            '矩': '矩', '陣': '阵', '圖': '图', '形': '形', '狀': '状',
            '態': '态', '樣': '样', '式': '式', '樣': '样', '種': '种',
            '類': '类', '別': '别', '級': '级', '階': '阶', '段': '段',
            '層': '层', '次': '次', '序': '序', '列': '列', '排': '排',
            '列': '列', '排': '排', '序': '序', '順': '顺', '序': '序',
            '逆': '逆', '正': '正', '反': '反', '對': '对', '錯': '错',
            '誤': '误', '差': '差', '異': '异', '同': '同', '似': '似',
            '近': '近', '遠': '远', '確': '确', '實': '实', '真': '真',
            '假': '假', '虛': '虚', '實': '实', '空': '空', '滿': '满',
            '充': '充', '足': '足', '夠': '够', '缺': '缺', '少': '少',
            '餘': '余', '剩': '剩', '盈': '盈', '虧': '亏', '損': '损',
            '失': '失', '得': '得', '獲': '获', '取': '取', '捨': '舍',
            '棄': '弃', '留': '留', '存': '存', '在': '在', '無': '无',
            '有': '有', '沒': '没', '不': '不', '非': '非', '未': '未',
            '已': '已', '經': '经', '曾': '曾', '常': '常', '恆': '恒',
            '永': '永', '久': '久', '暫': '暂', '時': '时', '瞬': '瞬',
            '連': '连', '續': '续', '斷': '断', '間': '间', '隔': '隔',
            '距': '距', '離': '离', '差': '差', '別': '别', '區': '区',
            '別': '别', '異': '异', '變': '变', '化': '化', '轉': '转',
            '換': '换', '移': '移', '動': '动', '靜': '静', '止': '止',
            '運': '运', '動': '动', '速': '速', '度': '度', '快': '快',
            '慢': '慢', '急': '急', '緩': '缓', '衝': '冲', '擊': '击',
            '碰': '碰', '撞': '撞', '接': '接', '觸': '触', '摸': '摸',
            '抓': '抓', '握': '握', '持': '持', '拿': '拿', '放': '放',
            '置': '置', '安': '安', '排': '排', '布': '布', '置': '置',
            '鋪': '铺', '設': '设', '建': '建', '造': '造', '製': '制',
            '作': '作', '創': '创', '建': '建', '立': '立', '樹': '树',
            '立': '立', '豎': '竖', '橫': '横', '縱': '纵', '斜': '斜',
            '曲': '曲', '直': '直', '彎': '弯', '曲': '曲', '折': '折',
            '疊': '叠', '重': '重', '複': '复', '單': '单', '雙': '双',
            '對': '对', '偶': '偶', '奇': '奇', '正': '正', '負': '负',
            '陽': '阳', '陰': '阴', '實': '实', '虛': '虚', '真': '真',
            '假': '假', '是': '是', '非': '非', '有': '有', '無': '无',
            '存': '存', '在': '在', '生': '生', '死': '死', '活': '活',
            '動': '动', '靜': '静', '動': '动', '態': '态', '狀': '状',
            '情': '情', '況': '况', '形': '形', '勢': '势', '態': '态',
            '景': '景', '象': '象', '物': '物', '質': '质', '量': '量',
            '數': '数', '據': '据', '資': '资', '料': '料', '信': '信',
            '息': '息', '消': '消', '息': '息', '音': '音', '聲': '声',
            '響': '响', '光': '光', '色': '色', '彩': '彩', '影': '影',
            '像': '像', '圖': '图', '畫': '画', '片': '片', '照': '照',
            '相': '相', '機': '机', '器': '器', '械': '械', '具': '具',
            '工': '工', '具': '具', '設': '设', '備': '备', '裝': '装',
            '置': '置', '配': '配', '件': '件', '零': '零', '件': '件',
            '部': '部', '分': '分', '整': '整', '體': '体', '系': '系',
            '統': '统', '網': '网', '絡': '络', '鏈': '链', '接': '接',
            '連': '连', '結': '结', '合': '合', '併': '并', '聚': '聚',
            '散': '散', '分': '分', '離': '离', '開': '开', '閉': '闭',
            '關': '关', '啟': '启', '動': '动', '停': '停', '止': '止',
            '運': '运', '轉': '转', '旋': '旋', '繞': '绕', '環': '环',
            '圈': '圈', '輪': '轮', '軸': '轴', '桿': '杆', '棒': '棒',
            '條': '条', '線': '线', '繩': '绳', '索': '索', '帶': '带',
            '鏈': '链', '條': '条', '板': '板', '塊': '块', '片': '片',
            '張': '张', '頁': '页', '紙': '纸', '書': '书', '本': '本',
            '冊': '册', '卷': '卷', '篇': '篇', '章': '章', '節': '节',
            '段': '段', '句': '句', '詞': '词', '字': '字', '符': '符',
            '號': '号', '標': '标', '記': '记', '記': '记', '錄': '录',
            '載': '载', '寫': '写', '讀': '读', '看': '看', '聽': '听',
            '說': '说', '講': '讲', '談': '谈', '論': '论', '議': '议',
            '討': '讨', '辯': '辩', '爭': '争', '鬥': '斗', '戰': '战',
            '勝': '胜', '敗': '败', '輸': '输', '贏': '赢', '得': '得',
            '失': '失', '成': '成', '敗': '败', '功': '功', '過': '过',
            '錯': '错', '誤': '误', '對': '对', '正': '正', '確': '确',
            '準': '准', '精': '精', '確': '确', '大': '大', '約': '约',
            '概': '概', '略': '略', '估': '估', '計': '计', '算': '算',
            '測': '测', '量': '量', '度': '度', '衡': '衡', '稱': '称',
            '重': '重', '輕': '轻', '厚': '厚', '薄': '薄', '粗': '粗',
            '細': '细', '硬': '硬', '軟': '软', '強': '强', '弱': '弱',
            '剛': '刚', '柔': '柔', '堅': '坚', '脆': '脆', '韌': '韧',
            '滑': '滑', '澀': '涩', '乾': '干', '濕': '湿', '冷': '冷',
            '熱': '热', '溫': '温', '涼': '凉', '暖': '暖', '寒': '寒',
            '暑': '暑', '燥': '燥', '潤': '润', '潮': '潮', '濕': '湿',
            '明': '明', '暗': '暗', '亮': '亮', '黑': '黑', '白': '白',
            '紅': '红', '綠': '绿', '藍': '蓝', '黃': '黄', '紫': '紫',
            '灰': '灰', '棕': '棕', '褐': '褐', '橙': '橙', '粉': '粉',
            '金': '金', '銀': '银', '銅': '铜', '鐵': '铁', '鋁': '铝',
            '錫': '锡', '鉛': '铅', '鋅': '锌', '鎳': '镍', '鉻': '铬',
            '錳': '锰', '鈷': '钴', '鎢': '钨', '鉬': '钼', '釩': '钒',
            '鈦': '钛', '鉑': '铂', '鈀': '钯', '銠': '铑', '銥': '铱',
            '鋨': '锇', '釕': '钌', '鋱': '铽', '鍀': '锝', '錸': '铼',
            '鎵': '镓', '鍺': '锗', '銦': '铟', '銻': '锑', '鉍': '铋',
            '釷': '钍', '鈾': '铀', '鈽': '钚', '鎇': '镅', '鋦': '锔',
            '鉲': '锎', '鑀': '锿', '鐆': '镄', '鍩': '锘', '鐒': '铹',
        }
        for trad, simp in traditional_to_simplified.items():
            text = text.replace(trad, simp)
        return text

    def _calc_regular(self):
        expr_str = self.regular_text.get_calc_text()
        if not expr_str:
            self._update_res_reg("请输入合法算式，按回车计算分数和小数结果\n示例：1/2//1/2、[2//(1/2//1/2)]+1", "#0078d7")
            return
        
        is_valid, error_msg = validate_regular_input(expr_str)
        if not is_valid:
            self._update_res_reg(error_msg, "#e63946")
            return
        
        try:
            expr = sp.sympify(expr_str, evaluate=True)
            expr = sp.nsimplify(expr, [sp.sqrt(2), sp.sqrt(3), sp.sqrt(5), sp.pi, sp.E])
            if expr in (sp.zoo, sp.oo, -sp.oo, sp.nan) or expr.has(sp.zoo, sp.oo, sp.nan):
                self._update_res_reg("错误：除数不能为0", "#e63946")
                return
            num_result = expr.evalf(8)
            if num_result in (sp.zoo, sp.oo, -sp.oo, sp.nan) or str(num_result) in ('zoo', 'oo', '-oo', 'nan'):
                self._update_res_reg("错误：除数不能为0", "#e63946")
                return
            
            if expr.is_rational:
                frac_result = sp.simplify(expr)
                if self.ai_regular_var.get():
                    self._update_res_reg("正在启动Ollama服务并调用AI解答，请稍候...\n（如果长时间无响应，请检查Ollama是否已安装并启动）", "#0078d7")
                    self._start_ai_regular_thread(expr_str, frac_result, num_result, True)
                else:
                    frac_str, dec_str = format_result(expr)
                    if frac_str:
                        display = f"原式：{expr_str}\n分数结果：{frac_str}\n小数结果：{dec_str}"
                    else:
                        display = f"原式：{expr_str}\n计算结果：{dec_str}"
                    self._update_res_reg(display, "#0078d7")
            else:
                frac_result = sp.nsimplify(expr, [sp.sqrt(2), sp.sqrt(3), sp.sqrt(5), sp.pi, sp.E])
                if self.ai_regular_var.get():
                    self._update_res_reg("正在启动Ollama服务并调用AI解答，请稍候...\n（如果长时间无响应，请检查Ollama是否已安装并启动）", "#0078d7")
                    self._start_ai_regular_thread(expr_str, frac_result, num_result, False)
                else:
                    frac_str, dec_str = format_result(expr)
                    if frac_str:
                        display = f"原式：{expr_str}\n分数结果：{frac_str}\n小数结果：{dec_str}"
                    else:
                        display = f"原式：{expr_str}\n计算结果：{dec_str}"
                    self._update_res_reg(display, "#0078d7")
        except sp.SympifyError:
            self._update_res_reg("错误：输入格式不正确，请检查括号匹配和运算符使用", "#e63946")
        except ZeroDivisionError:
            self._update_res_reg("错误：除数不能为0", "#e63946")
        except Exception as e:
            self._update_res_reg(f"计算错误：{str(e)[:50]}", "#e63946")

    def _start_ai_regular_thread(self, expr_str, frac_result, num_result, is_rational):
        self.ai_cancelled = False
        self._ai_output_buffer = "【AI解答过程】\n\n"
        
        def stream_callback(char):
            if self.ai_cancelled or not self.ai_regular_var.get():
                return
            self._ai_output_buffer += char
            cleaned = self._clean_ai_output(self._ai_output_buffer)
            self.after(0, lambda: self._update_res_reg(cleaned, "#0078d7"))
        
        def ai_thread():
            if self.ai_cancelled or not self.ai_regular_var.get():
                return
            result = self._call_ai_for_regular_stream(expr_str, frac_result, num_result, is_rational, stream_callback)
            if not self.ai_cancelled and self.ai_regular_var.get():
                cleaned = self._clean_ai_output(self._ai_output_buffer)
                cleaned += "\n\n此内容由AI生成，仅供参考，可能存在错误，请仔细核对"
                self.after(0, lambda: self._update_res_reg(cleaned, "#0078d7"))
        threading.Thread(target=ai_thread, daemon=True).start()

    def _call_ai_for_regular_stream(self, expr_str, frac_result, num_result, is_rational, stream_callback):
        prompt = """你是一个数学计算器助手.请务必使用简体中文(不得使用繁体字)解答以下算式,给出详细的解答过程.

算式编写规则:
- / 表示分数,如 1/2 表示二分之一
- // 表示除号,如 6//2 表示6除以2
- () 和 [] 都表示括号

算式:{}

计算结果:
- 分数结果:{}


请给出详细的解答过程,包括:
1. 解析算式
2. 计算步骤
3. 最终结果(分数)

重要格式要求:
- 必须使用简体中文,禁止使用繁体字
- 不要使用LaTeX格式(如$\\boxed{{}}$、$\\frac{{}}{{}}$等)
- 使用普通文本格式输出,如"分数结果:1/2"
- 分数用 a/b 格式表示,如 1/2、3/4
- 计算过程中必须先把所有小数化为分数计算，不能直接用小数计算
- 最终结果必须严格按照以下格式输出(不要使用花括号):
  原式:{}
  分数结果:{}
- 重要:最终结果必须与上面提供的"分数结果"完全一致,不要自行计算错误的结果
- 只给出计算过程和结果,不要输出多余的解释性文字""".format(expr_str, frac_result, num_result, expr_str, frac_result, num_result)
        
        result = call_ollama_ai(prompt, stream_callback=stream_callback)
        if result:
            return f"【AI解答过程】\n\n{result}\n\n此内容由AI生成，仅供参考，请仔细核对"
        else:
            return f"AI解答失败，显示基础解答：\n\n原式：{expr_str}\n分数结果：{frac_result}\n小数结果：{num_result}"

    def _create_equation_panel(self):
        self.equation_panel = tk.Frame(self.panel_container, bg="white")
        self.equation_entries = []
        
        ai_bar = tk.Frame(self.equation_panel, bg="white")
        ai_bar.pack(fill=tk.X, padx=15, pady=(0, 5))
        
        self.ai_eq_progress_label = tk.Label(ai_bar, text="", font=FONT_SM, bg="white", fg="#e63946")
        self.ai_eq_progress_label.pack(anchor=tk.W)
        
        ai_cb_frame = tk.Frame(ai_bar, bg="white")
        ai_cb_frame.pack(anchor=tk.W)
        
        self.ai_equation_var = tk.BooleanVar(value=False)
        ai_cb = tk.Checkbutton(ai_cb_frame, variable=self.ai_equation_var,
                               text="启用本地AI解答", font=FONT_SM,
                               bg="white", fg="#2e8b57", selectcolor="white",
                               activebackground="white", activeforeground="#2e8b57",
                               command=lambda: self._on_ai_checkbox_change(True))
        ai_cb.pack(side=tk.LEFT)
        
        self.ai_eq_stop_btn = tk.Button(ai_cb_frame, text="终止安装", font=FONT_SM,
                                        bg="#e63946", fg="white", bd=0, padx=10,
                                        command=self._stop_install)
        
        top_bar = tk.Frame(self.equation_panel, bg="white", height=50)
        top_bar.pack(fill=tk.X, pady=(0, 10))
        top_bar.pack_propagate(False)
        
        tip = tk.Label(top_bar, text="输入说明：支持任意英文未知数、//除号、()/[]括号（例：a//(1/2)=b、x+y=10）",
                       font=FONT_SM, bg="white", fg="#0078d7", wraplength=1200)
        tip.pack(side=tk.LEFT, padx=15, fill=tk.X, expand=True)
        
        self.btn_add = tk.Button(top_bar, text="添加方程", command=self.add_equation,
                                 font=FONT_SM, bg="#0078d7", fg="white", bd=0, padx=20, pady=5)
        self.btn_add.pack(side=tk.RIGHT, padx=15)

        res_frame = tk.Frame(self.equation_panel, bg="white")
        res_frame.pack(fill=tk.X, padx=15, pady=10, side=tk.BOTTOM)
        
        self.res_canvas = tk.Canvas(res_frame, bg="white", highlightthickness=0, height=469)
        res_scroll = ttk.Scrollbar(res_frame, orient=tk.VERTICAL, command=self.res_canvas.yview)
        res_inner = tk.Frame(self.res_canvas, bg="white")
        
        res_inner.bind(
            "<Configure>",
            lambda e: self.res_canvas.configure(scrollregion=self.res_canvas.bbox("all"))
        )
        
        res_canvas_window = self.res_canvas.create_window((0, 0), window=res_inner, anchor="nw")
        
        def on_res_canvas_configure(e):
            self.res_canvas.itemconfig(res_canvas_window, width=e.width)
        self.res_canvas.bind("<Configure>", on_res_canvas_configure)
        
        self.res_canvas.configure(yscrollcommand=res_scroll.set)
        
        self.res_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        res_scroll.pack(side=tk.RIGHT, fill=tk.Y, padx=(10, 0))
        
        self.res_eq = tk.Text(res_inner, font=FONT_MID, bg="white", fg="#0078d7", 
                              wrap=tk.WORD, relief=tk.FLAT, padx=10, pady=10,
                              state=tk.DISABLED, height=9)
        self.res_eq.pack(fill=tk.BOTH, expand=True)
        
        def update_scroll_region(event=None):
            res_inner.update_idletasks()
            self.res_canvas.configure(scrollregion=self.res_canvas.bbox("all"))
        
        self.res_eq.bind("<Configure>", update_scroll_region)
        
        def on_mousewheel(event):
            self.res_canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        self.res_eq.bind("<MouseWheel>", on_mousewheel)
        
        self._update_res_eq("请输入方程，按回车求解\n示例：a//1/2=b、x+y=10", "#0078d7")

        eq_container = tk.Frame(self.equation_panel, bg="white")
        eq_container.pack(fill=tk.BOTH, expand=True, padx=15, pady=(0, 10))
        
        scroll_canvas = tk.Canvas(eq_container, bg="white", highlightthickness=0)
        scroll_bar = ttk.Scrollbar(eq_container, orient=tk.VERTICAL, command=scroll_canvas.yview)
        scrollable_frame = tk.Frame(scroll_canvas, bg="white")

        scrollable_frame.bind(
            "<Configure>",
            lambda e: scroll_canvas.configure(scrollregion=scroll_canvas.bbox("all"))
        )
        
        self.canvas_window = scroll_canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        
        def on_canvas_configure(e):
            scroll_canvas.itemconfig(self.canvas_window, width=e.width)
        scroll_canvas.bind("<Configure>", on_canvas_configure)
        
        scroll_canvas.configure(yscrollcommand=scroll_bar.set)

        scroll_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll_bar.pack(side=tk.RIGHT, fill=tk.Y, padx=(10, 0))
        
        self.inner_eq = scrollable_frame
        self.scroll_canvas = scroll_canvas
        
        self.add_equation()

    def _update_res_eq(self, text, fg_color="#0078d7"):
        self.res_eq.config(state=tk.NORMAL)
        self.res_eq.delete("1.0", tk.END)
        self.res_eq.insert("1.0", text.rstrip())
        self.res_eq.config(fg=fg_color, state=tk.DISABLED)
        self.res_eq.update_idletasks()
        self.res_canvas.configure(scrollregion=self.res_canvas.bbox("all"))
        self.res_eq.see(tk.END)

    def add_equation(self):
        idx = len(self.equation_entries) + 1
        eq_frame = tk.Frame(self.inner_eq, bg="white")
        eq_frame.pack(fill=tk.X, pady=5, padx=5)

        lbl_num = tk.Label(eq_frame, text=f"方程 {idx}:", font=FONT_TINY, bg="white", width=8)
        lbl_num.pack(side=tk.LEFT, padx=(0, 5))
        
        btn_del = tk.Button(eq_frame, text="删除", command=lambda f=eq_frame: self.del_equation(f),
                            font=FONT_TINY, bg="#f5f5f5", fg="#e63946", bd=1, width=6)
        btn_del.pack(side=tk.RIGHT, padx=(5, 0))
        
        eq_text = RestrictedTextBox(
            eq_frame,
            placeholder=f"方程 {idx}（例：a//1/2=b、x+y=10）",
            calc_callback=self._solve_equations,
            is_equation=True,
            auto_calc=False,
            height=1
        )
        eq_text.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))
        
        self.equation_entries.append((eq_frame, lbl_num, eq_text, btn_del))

    def del_equation(self, frame):
        if len(self.equation_entries) <= 1:
            messagebox.showinfo("提示", "至少保留1个方程！")
            return
        for i, (eq_frame, lbl_num, eq_text, btn_del) in enumerate(self.equation_entries):
            if eq_frame == frame:
                eq_frame.destroy()
                del self.equation_entries[i]
                self._renumber_equations()
                self._solve_equations()
                break

    def _renumber_equations(self):
        for new_idx, (eq_frame, lbl_num, eq_text, btn_del) in enumerate(self.equation_entries, 1):
            lbl_num.config(text=f"方程 {new_idx}:")
            eq_text.placeholder = f"方程 {new_idx}（例：a//1/2=b、x+y=10）"
            if not eq_text.get("1.0", tk.END).strip():
                eq_text._set_placeholder()

    def _generate_equation_steps(self, raw_equations, equations, symbols, solutions):
        if self.ai_ready and self.ai_equation_var.get():
            return self._call_ai_for_equation(raw_equations, equations, symbols, solutions)
        
        steps = "【解答过程】\n\n"
        
        steps += "步骤1：识别方程\n"
        for i, eq in enumerate(raw_equations, 1):
            if eq:
                steps += f"  方程{i}：{eq}\n"
        steps += "\n"
        
        steps += "步骤2：识别未知数\n"
        var_list = list(symbols.keys())
        steps += f"  未知数：{', '.join(var_list)}\n\n"
        
        steps += "步骤3：建立方程组\n"
        for i, eq in enumerate(equations, 1):
            steps += f"  方程{i}：{eq}\n"
        steps += "\n"
        
        steps += "步骤4：求解方程\n"
        steps += f"  使用代数方法求解方程组...\n\n"
        
        steps += "步骤5：得出解\n"
        for i, sol in enumerate(solutions, 1):
            if len(solutions) > 1:
                steps += f"  解{i}：\n"
            for var, val in sol.items():
                frac_str, dec_str = format_result(val)
                if frac_str:
                    steps += f"    分数结果：{var} = {frac_str}\n"
                    steps += f"    小数结果：{var} = {dec_str}\n"
                else:
                    steps += f"    小数结果：{var} = {dec_str}\n"
        
        return steps

    def _call_ai_for_equation(self, raw_equations, equations, symbols, solutions):
        eq_list = [eq for eq in raw_equations if eq]
        var_list = list(symbols.keys())
        
        sol_text = ""
        for i, sol in enumerate(solutions, 1):
            if len(solutions) > 1:
                sol_text += f"解{i}：\n"
            for var, val in sol.items():
                frac_str, dec_str = format_result(val)
                if frac_str:
                    sol_text += "  {} = {}(小数:{})\n".format(var, frac_str, dec_str)
                else:
                    sol_text += "  {} = {}\n".format(var, dec_str)
        
        prompt = """你是一个数学计算器助手.请务必使用简体中文(不得使用繁体字)解答以下方程/方程组,给出详细的解答过程.

算式编写规则:
- / 表示分数,如 1/2 表示二分之一
- // 表示除号,如 6//2 表示6除以2
- () 和 [] 都表示括号
- = 表示等号,方程格式为"表达式 = 0"或"表达式 = 值"
- 运算优先级:括号内优先,然后乘除,最后加减
- 示例:((1/2+0.5)+1)*2=x 表示先算括号内(1/2+0.5+1)=2,再乘以2,得4

方程:
{}

未知数:{}

求解结果:
分数结果：{}

请给出详细的解答过程,包括:
1. 识别方程和未知数
2. 建立方程组
3. 求解步骤
4. 最终结果(仅分数)

重要格式要求:
- 必须使用简体中文,禁止使用繁体字
- 不要使用LaTeX格式(如$\\boxed{{}}$、$\\frac{{}}{{}}$等)
- 使用普通文本格式输出,如"x = 1/2"
- 计算过程中必须先把所有小数化为分数计算，不能直接用小数计算
- 最终结果必须严格按照以下格式输出(不要使用花括号):
  输入的方程:
  1:   <方程1,实际需要替换为输入的方程1>
  ...
  
  求解结果:
    分数结果:x = 1/3(如果有多个未知数，需要分别输出每个未知数的结果，只输出分数结果，每个未知数都要输出结果，不要只输出一个未知数的结果)
    分数结果:y = 2/3(如果有更多未知数，需要照该格式分别输出每个未知数的结果)
    ……
- 不要输出"Thinking..."、"思考中"等内容
- 不要输出多余的解释性文字,直接给出计算过程和结果
- 尽可能使用简单方法解答,不要使用复杂方法
- 最终结果部分必须严格按照"输入的方程:"、"求解结果:"、"分数结果:"的格式输出
- 重要:最终结果必须与上面提供的"求解结果"完全一致,不要自行计算错误的结果
- 重要:只输出上面列出的方程的解,不要输出额外的方程""".format(
            "\n".join(["{}. {}".format(i+1, eq) for i, eq in enumerate(eq_list)]),
            ", ".join(var_list),
            sol_text
        )
        
        result = call_ollama_ai(prompt)
        if result:
            if result.startswith("ERROR:"):
                return f"AI解答失败：\n\n{result}\n\n显示基础解答：\n\n方程：{eq_list}\n求解结果：\n{sol_text}"
            result = self._clean_ai_output(result)
            return f"【AI解答过程】\n\n{result}\n\n以上内容由AI生成，仅供参考,可能存在错误，请仔细核对"
        else:
            return f"AI解答失败，显示基础解答：\n\n方程：{eq_list}\n求解结果：\n{sol_text}"

    def _solve_equations(self):
        equations = []
        raw_equations = []
        all_vars = set()
        errors = []
        
        for eq_frame, lbl_num, eq_text, btn_del in self.equation_entries:
            eq_str = eq_text.get_calc_text()
            raw_equations.append(eq_str)
            if not eq_str:
                continue
            
            is_valid, error_msg = validate_equation_input(eq_str)
            if not is_valid:
                errors.append(f"方程 {len(raw_equations)}：{error_msg}")
                continue
            
            var_names = REG_VARS.findall(eq_str)
            all_vars.update(var_names)
        
        if errors:
            self._update_res_eq("输入错误：\n" + "\n".join(errors), "#e63946")
            return
        
        if not all_vars:
            self._update_res_eq("请输入含英文未知数的方程，按回车求解\n示例：a//1/2=b、x+y=10", "#0078d7")
            return
        symbols = {name: sp.Symbol(name, real=True) for name in all_vars}
        for idx, eq_str in enumerate(raw_equations):
            if not eq_str:
                continue
            try:
                if "=" in eq_str:
                    left, right = eq_str.split("=", 1)
                    lhs = sp.sympify(left.strip(), locals=symbols)
                    rhs = sp.sympify(right.strip(), locals=symbols)
                    if lhs in (sp.zoo, sp.oo, -sp.oo, sp.nan) or rhs in (sp.zoo, sp.oo, -sp.oo, sp.nan):
                        errors.append(f"方程 {idx+1}：除数不能为0")
                        continue
                    if lhs.has(sp.zoo, sp.oo, sp.nan) or rhs.has(sp.zoo, sp.oo, sp.nan):
                        errors.append(f"方程 {idx+1}：包含无效运算（除数为0）")
                        continue
                    equations.append(sp.Eq(lhs, rhs))
                else:
                    expr = sp.sympify(eq_str, locals=symbols)
                    if expr in (sp.zoo, sp.oo, -sp.oo, sp.nan) or expr.has(sp.zoo, sp.oo, sp.nan):
                        errors.append(f"方程 {idx+1}：除数不能为0")
                        continue
                    equations.append(sp.Eq(expr, 0))
            except sp.SympifyError:
                errors.append(f"方程 {idx+1}：格式错误，请检查括号匹配和运算符使用")
                continue
            except Exception as e:
                errors.append(f"方程 {idx+1}：解析错误 - {str(e)[:30]}")
                continue
        
        if errors:
            self._update_res_eq("输入错误：\n" + "\n".join(errors), "#e63946")
            return
        
        if not equations:
            self._update_res_eq("请输入合法的方程，支持//除号、()/[]括号", "#0078d7")
            return
        try:
            solutions = sp.solve(equations, list(symbols.values()), dict=True, real=True)
            if not solutions:
                self._update_res_eq("此方程/方程组无实数解", "#e63946")
                return
            
            if self.ai_equation_var.get():
                self._update_res_eq("正在启动Ollama服务并调用AI解答，请稍候...\n（如果长时间无响应，请检查Ollama是否已安装并启动）", "#0078d7")
                self._start_ai_equation_thread(raw_equations, equations, symbols, solutions)
            else:
                res_text = "输入的方程：\n"
                for i, eq in enumerate(raw_equations, 1):
                    if eq:
                        res_text += f"  {i}：   {eq}\n"
                res_text += "\n求解结果：\n"
                for i, sol in enumerate(solutions, 1):
                    if len(solutions) > 1:
                        res_text += f"  解 {i}：\n"
                    for var, val in sol.items():
                        frac_str, dec_str = format_result(val)
                        if frac_str:
                            res_text += f"    分数结果：{var} = {frac_str}\n"
                            res_text += f"    小数结果：{var} = {dec_str}\n"
                        else:
                            res_text += f"    小数结果：{var} = {dec_str}\n"
                self._update_res_eq(res_text, "#0078d7")
        except Exception as e:
            self._update_res_eq(f"求解失败：{str(e)[:50]}", "#e63946")

    def _start_ai_equation_thread(self, raw_equations, equations, symbols, solutions):
        self.ai_cancelled = False
        self._ai_eq_output_buffer = "【AI解答过程】\n\n"
        
        def stream_callback(char):
            if self.ai_cancelled or not self.ai_equation_var.get():
                return
            self._ai_eq_output_buffer += char
            cleaned = self._clean_ai_output(self._ai_eq_output_buffer)
            self.after(0, lambda: self._update_res_eq(cleaned, "#0078d7"))
        
        def ai_thread():
            if self.ai_cancelled or not self.ai_equation_var.get():
                return
            result = self._call_ai_for_equation_stream(raw_equations, equations, symbols, solutions, stream_callback)
            if not self.ai_cancelled and self.ai_equation_var.get():
                cleaned = self._clean_ai_output(self._ai_eq_output_buffer)
                cleaned += "\n\n此内容由AI生成，仅供参考，可能存在错误，请仔细核对"
                self.after(0, lambda: self._update_res_eq(cleaned, "#0078d7"))
        threading.Thread(target=ai_thread, daemon=True).start()

    def _call_ai_for_equation_stream(self, raw_equations, equations, symbols, solutions, stream_callback):
        eq_list = [eq for eq in raw_equations if eq]
        var_list = list(symbols.keys())
        
        sol_text = ""
        for i, sol in enumerate(solutions, 1):
            if len(solutions) > 1:
                sol_text += f"解{i}：\n"
            for var, val in sol.items():
                frac_str, dec_str = format_result(val)
                if frac_str:
                    sol_text += "  {} = {}(小数:{})\n".format(var, frac_str, dec_str)
                else:
                    sol_text += "  {} = {}\n".format(var, dec_str)
        
        prompt = """你是一个数学计算器助手.请务必使用简体中文(不得使用繁体字)解答以下方程/方程组,给出详细的解答过程.

算式编写规则:
- / 表示分数,如 1/2 表示二分之一
- // 表示除号,如 6//2 表示6除以2
- () 和 [] 都表示括号
- = 表示等号,方程格式为"表达式 = 0"或"表达式 = 值"
- 运算优先级:括号内优先,然后乘除,最后加减
- 示例:((1/2+0.5)+1)*2=x 表示先算括号内(1/2+0.5+1)=2,再乘以2,得4

方程:
{}

未知数:{}

求解结果:
{}

请给出详细的解答过程,包括:
1. 识别方程和未知数
2. 建立方程组
3. 求解步骤
4. 最终结果(分数和小数)

重要格式要求:
- 必须使用简体中文,禁止使用繁体字
- 不要使用LaTeX格式(如$\\boxed{{}}$、$\\frac{{}}{{}}$等)
- 使用普通文本格式输出,如"x = 1/2"、"y = 0.5"
- 分数用 a/b 格式表示,如 1/2、3/4
- 最终结果必须严格按照以下格式输出(不要使用花括号):
  输入的方程:
  1:   方程1
  2:   方程2
  ...
  
  求解结果:
    分数结果:x = 1/3
    小数结果:x = 0.33333333(为近似值)
  (注意:如果小数是精确值,如0.5、0.25、0.75等,不要加"(为近似值)";如果是无限循环小数,如0.33333333、0.66666666等,必须加"(为近似值)")""".format(
            "\n".join(["{}. {}".format(i+1, eq) for i, eq in enumerate(eq_list)]),
            ", ".join(var_list),
            sol_text
        )
        
        result = call_ollama_ai(prompt, stream_callback=stream_callback)
        if result:
            return f"【AI解答过程】\n\n{result}\n\n此内容由AI生成，仅供参考，可能存在错误，请仔细核对"
        else:
            return f"AI解答失败，显示基础解答：\n\n方程：{eq_list}\n求解结果：\n{sol_text}"

if __name__ == "__main__":
    print("程序启动...")
    app = CalculatorApp()
    app.mainloop()