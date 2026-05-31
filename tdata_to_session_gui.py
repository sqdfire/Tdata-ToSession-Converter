import os
import sys
import asyncio
import threading
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, ttk, scrolledtext

# Попытка импортировать opentele
try:
    from opentele.td import TDesktop
    from opentele.api import UseCurrentSession
except ImportError:
    # Если библиотек нет, покажем окно об ошибке
    import tkinter.messagebox as messagebox
    root = tk.Tk()
    root.withdraw()
    messagebox.showerror(
        "Ошибка зависимости",
        "Для работы конвертера необходимо установить библиотеки 'opentele' и 'pycryptodome'.\n\n"
        "Выполните команду в терминале:\n"
        "pip install opentele pycryptodome"
    )
    sys.exit(1)

# Цветовая палитра: Черно-фиолетовый премиум стиль
BG_COLOR = "#0A0712"          # Очень темный фиолетово-черный фон
CARD_COLOR = "#130E26"        # Темная фиолетовая карточка панели
ACCENT_COLOR = "#7C3AED"      # Яркий фиолетовый акцент (кнопки, прогрессбар)
ACCENT_HOVER = "#9061F3"      # Цвет кнопок при наведении
BORDER_COLOR = "#2D1E4E"      # Фиолетовая рамка
TEXT_COLOR = "#E2E8F0"        # Светло-серый текст
TEXT_MUTED = "#94A3B8"        # Приглушенный текст
SUCCESS_COLOR = "#10B981"     # Изумрудный зеленый для успешных логов
ERROR_COLOR = "#EF4444"       # Красный для ошибок
WARNING_COLOR = "#F59E0B"     # Желтый для предупреждений

class TDataConverterApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Telegram TData -> Session Converter")
        self.root.geometry("680x600")
        self.root.minsize(600, 500)
        self.root.configure(bg=BG_COLOR)
        
        self.selected_path = tk.StringVar(value="")
        self.conversion_running = False
        
        # Настройка кастомных стилей
        self.setup_styles()
        # Построение интерфейса
        self.create_widgets()
        
    def setup_styles(self):
        style = ttk.Style()
        style.theme_use("default")
        
        # Стилизация прогрессбара
        style.configure("Violet.Horizontal.TProgressbar",
            troughcolor=BG_COLOR,
            background=ACCENT_COLOR,
            thickness=12,
            borderwidth=0
        )
        
    def create_widgets(self):
        # Главный контейнер (Padding)
        main_frame = tk.Frame(self.root, bg=BG_COLOR, padx=20, pady=20)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Заголовок приложения
        title_label = tk.Label(
            main_frame,
            text="🔮 TData to Session Converter",
            font=("Inter", 18, "bold"),
            fg="#FFFFFF",
            bg=BG_COLOR
        )
        title_label.pack(anchor="w", pady=(0, 5))
        
        subtitle_label = tk.Label(
            main_frame,
            text="Сконвертируйте ваши папки TData в файлы .session для загрузки в бота.",
            font=("Inter", 10),
            fg=TEXT_MUTED,
            bg=BG_COLOR
        )
        subtitle_label.pack(anchor="w", pady=(0, 20))
        
        # --- КАРТОЧКА ПАНЕЛИ ВЫБОРА ---
        selection_card = tk.Frame(
            main_frame,
            bg=CARD_COLOR,
            bd=1,
            highlightbackground=BORDER_COLOR,
            highlightthickness=1,
            padx=15,
            pady=15
        )
        selection_card.pack(fill=tk.X, pady=(0, 20))
        
        path_label = tk.Label(
            selection_card,
            text="Выберите директорию с вашими аккаунтами:",
            font=("Inter", 10, "bold"),
            fg=TEXT_COLOR,
            bg=CARD_COLOR
        )
        path_label.pack(anchor="w", pady=(0, 8))
        
        # Поле ввода пути и кнопка обзора
        path_frame = tk.Frame(selection_card, bg=CARD_COLOR)
        path_frame.pack(fill=tk.X)
        
        self.path_entry = tk.Entry(
            path_frame,
            textvariable=self.selected_path,
            font=("Consolas", 10),
            bg=BG_COLOR,
            fg=TEXT_COLOR,
            insertbackground=TEXT_COLOR,
            bd=0,
            highlightthickness=1,
            highlightbackground=BORDER_COLOR,
            highlightcolor=ACCENT_COLOR
        )
        self.path_entry.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, ipady=8, padx=(0, 10))
        
        browse_btn = tk.Button(
            path_frame,
            text="Обзор 📁",
            font=("Inter", 9, "bold"),
            bg=ACCENT_COLOR,
            fg="#FFFFFF",
            activebackground=ACCENT_HOVER,
            activeforeground="#FFFFFF",
            bd=0,
            padx=15,
            pady=6,
            cursor="hand2",
            command=self.browse_folder
        )
        browse_btn.pack(side=tk.RIGHT)
        
        # --- КНОПКА ЗАПУСКА И СТАТУС ---
        action_frame = tk.Frame(main_frame, bg=BG_COLOR)
        action_frame.pack(fill=tk.X, pady=(0, 15))
        
        self.start_btn = tk.Button(
            action_frame,
            text="🚀 Запустить конвертацию",
            font=("Inter", 11, "bold"),
            bg="#10B981", # Зеленая кнопка запуска
            fg="#FFFFFF",
            activebackground="#059669",
            activeforeground="#FFFFFF",
            bd=0,
            pady=10,
            cursor="hand2",
            command=self.start_conversion_thread
        )
        self.start_btn.pack(fill=tk.X)
        
        # Прогрессбар
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(
            main_frame,
            variable=self.progress_var,
            style="Violet.Horizontal.TProgressbar",
            maximum=100
        )
        self.progress_bar.pack(fill=tk.X, pady=(0, 15))
        
        # --- КОНСОЛЬ ЛОГИРОВАНИЯ ---
        console_label = tk.Label(
            main_frame,
            text="Лог конвертации:",
            font=("Inter", 10, "bold"),
            fg=TEXT_COLOR,
            bg=BG_COLOR
        )
        console_label.pack(anchor="w", pady=(0, 5))
        
        self.log_widget = scrolledtext.ScrolledText(
            main_frame,
            font=("Consolas", 9),
            bg=CARD_COLOR,
            fg=TEXT_COLOR,
            insertbackground=TEXT_COLOR,
            bd=0,
            highlightthickness=1,
            highlightbackground=BORDER_COLOR
        )
        self.log_widget.pack(fill=tk.BOTH, expand=True)
        
        # Настройка цветовых тегов для лога
        self.log_widget.tag_config("info", foreground=TEXT_COLOR)
        self.log_widget.tag_config("muted", foreground=TEXT_MUTED)
        self.log_widget.tag_config("success", foreground=SUCCESS_COLOR, font=("Consolas", 9, "bold"))
        self.log_widget.tag_config("error", foreground=ERROR_COLOR, font=("Consolas", 9, "bold"))
        self.log_widget.tag_config("warning", foreground=WARNING_COLOR, font=("Consolas", 9, "bold"))
        self.log_widget.tag_config("title", foreground="#A78BFA", font=("Consolas", 10, "bold"))
        
        # Приветственное сообщение
        self.log("=== ГОТОВ К РАБОТЕ ===", "title")
        self.log("1. Нажмите кнопку 'Обзор' и выберите папку, где лежат ваши аккаунты с TData.\n"
                 "2. Нажмите зеленый запуск. Конвертер автоматически найдет все tdata и сделает сессии.\n"
                 "3. Готовые файлы будут лежать в созданной папке 'output_sessions' внутри вашей папки.", "muted")
                 
    def browse_folder(self):
        folder = filedialog.askdirectory(title="Выберите папку с аккаунтами TData")
        if folder:
            self.selected_path.set(folder)
            
    def log(self, message, tag="info"):
        self.log_widget.insert(tk.END, message + "\n", tag)
        self.log_widget.see(tk.END)
        
    def start_conversion_thread(self):
        if self.conversion_running:
            return
            
        path_str = self.selected_path.get().strip()
        if not path_str:
            self.log("❌ Ошибка: выберите директорию с аккаунтами!", "error")
            return
            
        input_dir = Path(path_str)
        if not input_dir.exists() or not input_dir.is_dir():
            self.log(f"❌ Ошибка: Путь '{path_str}' не найден!", "error")
            return
            
        # Блокируем кнопку запуска
        self.conversion_running = True
        self.start_btn.config(state=tk.DISABLED, bg="#475569", text="⏳ Конвертация выполняется...")
        self.progress_var.set(0)
        
        # Запускаем в отдельном потоке, чтобы GUI не зависал
        thread = threading.Thread(target=self.run_conversion_async, args=(input_dir,))
        thread.daemon = True
        thread.start()
        
    def run_conversion_async(self, input_dir):
        # Настройка политики EventLoop для потока в Windows
        if sys.platform == "win32":
            asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
            
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            loop.run_until_complete(self.convert_process(input_dir))
        finally:
            loop.close()
            # Разблокируем кнопку в главном GUI потоке
            self.root.after(0, self.finish_ui_state)
            
    def finish_ui_state(self):
        self.conversion_running = False
        self.start_btn.config(state=tk.NORMAL, bg="#10B981", text="🚀 Запустить конвертацию")
        
    async def convert_single_tdata(self, tdata_path: Path, output_session_path: Path) -> tuple[bool, str]:
        """Конвертирует tdata и возвращает (успех, имя_аккаунта)"""
        client = None
        try:
            # 1. Загрузка TDesktop
            tdesk = TDesktop(str(tdata_path))
            if not tdesk.isLoaded():
                return False, "В этой папке tdata нет активной сессии (разлогинена)"
                
            # 2. Создание клиента ToTelethon (таймаут 30 секунд на генерацию)
            try:
                client = await asyncio.wait_for(
                    tdesk.ToTelethon(session=str(output_session_path), flag=UseCurrentSession),
                    timeout=30.0
                )
            except asyncio.TimeoutError:
                return False, "Таймаут создания сессии (возможно, файлы повреждены)"
                
            # 3. Подключение к Telegram (таймаут 15 секунд, чтобы не зависать при блокировках или отсутствии сети)
            try:
                await asyncio.wait_for(client.connect(), timeout=15.0)
            except asyncio.TimeoutError:
                return False, "Таймаут подключения к Telegram (нужен VPN, прокси или нет сети)"
            except Exception as conn_err:
                return False, f"Ошибка подключения к Telegram: {conn_err}"
                
            # 4. Проверка авторизации (таймаут 10 секунд)
            try:
                is_auth = await asyncio.wait_for(client.is_user_authorized(), timeout=10.0)
            except asyncio.TimeoutError:
                await client.disconnect()
                return False, "Таймаут проверки авторизации"
            
            if is_auth:
                try:
                    me = await asyncio.wait_for(client.get_me(), timeout=10.0)
                    name = f"@{me.username}" if me.username else f"{me.first_name}"
                except Exception:
                    name = "Авторизован (имя не получено)"
                await client.disconnect()
                return True, name
            else:
                await client.disconnect()
                return False, "Сессия не авторизована (аккаунт разлогинен в Telegram Desktop)"
                
        except BaseException as e:
            if client:
                try:
                    await client.disconnect()
                except:
                    pass
            if output_session_path.exists():
                try:
                    os.remove(output_session_path)
                except:
                    pass
            err_str = str(e)
            if "No account has been loaded" in err_str:
                return False, "В этой папке tdata нет активной сессии (разлогинена)"
            return False, err_str

            
    async def convert_process(self, input_dir):
        self.root.after(0, lambda: self.log(f"\n🔍 Сканирование папки: {input_dir}", "title"))
        
        # Поиск папок tdata
        tdata_folders = []
        if input_dir.name == "tdata":
            tdata_folders.append(input_dir)
        else:
            for root, dirs, files in os.walk(input_dir):
                if "tdata" in dirs:
                    tdata_folders.append(Path(root) / "tdata")
                elif "key_datas" in files and Path(root).name != "output_sessions":
                    tdata_folders.append(Path(root))
                    
        tdata_folders = list(set(tdata_folders))
        
        if not tdata_folders:
            self.root.after(0, lambda: self.log("❌ Не найдено папок tdata в указанной директории!", "error"))
            return
            
        self.root.after(0, lambda: self.log(f"Найдено аккаунтов TData для обработки: {len(tdata_folders)}\n", "info"))
        
        output_dir = input_dir / "output_sessions"
        output_dir.mkdir(exist_ok=True)
        
        success_count = 0
        fail_count = 0
        total = len(tdata_folders)
        
        for idx, tdata_path in enumerate(tdata_folders, 1):
            parent_name = tdata_path.parent.name if tdata_path.name == "tdata" else tdata_path.name
            if not parent_name or parent_name == input_dir.name:
                session_name = f"account_{idx}.session"
            else:
                session_name = f"{parent_name}.session"
                
            output_path = output_dir / session_name
            
            # Логируем начало обработки в GUI
            msg_start = f"[{idx}/{total}] Обработка: {parent_name}..."
            self.root.after(0, lambda m=msg_start: self.log(m, "info"))
            
            success, detail = await self.convert_single_tdata(tdata_path, output_path)
            
            if success:
                success_count += 1
                msg_res = f"  👉 Успех! Аккаунт: {detail}\n"
                self.root.after(0, lambda m=msg_res: self.log(m, "success"))
            else:
                fail_count += 1
                msg_res = f"  👉 Ошибка: {detail}\n"
                self.root.after(0, lambda m=msg_res: self.log(m, "error"))
                
            # Обновляем прогрессбар
            progress_pct = (idx / total) * 100
            self.root.after(0, lambda p=progress_pct: self.progress_var.set(p))
            await asyncio.sleep(0.1)
            
        # Логируем финал
        self.root.after(0, lambda: self.log("=" * 50, "title"))
        self.root.after(0, lambda: self.log("🎉 КОНВЕРТАЦИЯ ЗАВЕРШЕНА!", "success"))
        self.root.after(0, lambda: self.log(f"Успешно сконвертировано: {success_count}", "success"))
        self.root.after(0, lambda: self.log(f"Ошибок: {fail_count}", "error" if fail_count > 0 else "info"))
        self.root.after(0, lambda: self.log(f"📂 Результаты сохранены в папку: {output_dir.resolve()}", "title"))
        self.root.after(0, lambda: self.log("\nПеретащите готовые файлы .session в ваш Telegram-управляющий бот!", "warning"))
        self.root.after(0, lambda: self.log("=" * 50, "title"))

if __name__ == "__main__":
    root = tk.Tk()
    app = TDataConverterApp(root)
    root.mainloop()
