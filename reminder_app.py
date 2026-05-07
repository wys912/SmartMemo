import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import sqlite3
import threading
import time
from datetime import datetime
import winsound
import ctypes
from ctypes import wintypes

class ReminderApp:
    def __init__(self, root):
        self.root = root
        self.root.title("智能提醒助手")
        self.root.geometry("500x600")
        self.root.resizable(False, False)

        # 数据库初始化
        self.init_database()

        # 创建界面
        self.create_widgets()

        # 启动后台检查线程
        self.check_thread = threading.Thread(target=self.check_reminders, daemon=True)
        self.check_thread.start()

        # 加载现有提醒
        self.load_reminders()

    def init_database(self):
        """初始化SQLite数据库"""
        self.conn = sqlite3.connect('reminders.db')
        self.cursor = self.conn.cursor()
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS reminders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                content TEXT NOT NULL,
                reminder_time TEXT NOT NULL,
                completed INTEGER DEFAULT 0,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        self.conn.commit()

    def create_widgets(self):
        """创建界面组件"""
        # 主框架
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

        # 提醒内容输入
        ttk.Label(main_frame, text="提醒内容:").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.content_text = scrolledtext.ScrolledText(main_frame, width=50, height=4, wrap=tk.WORD)
        self.content_text.grid(row=1, column=0, columnspan=2, pady=5)

        # 日期时间选择
        ttk.Label(main_frame, text="提醒时间:").grid(row=2, column=0, sticky=tk.W, pady=5)

        datetime_frame = ttk.Frame(main_frame)
        datetime_frame.grid(row=3, column=0, columnspan=2, pady=5)

        # 日期输入
        ttk.Label(datetime_frame, text="日期:").grid(row=0, column=0, padx=5)
        self.date_entry = ttk.Entry(datetime_frame, width=12)
        self.date_entry.grid(row=0, column=1, padx=5)
        self.date_entry.insert(0, datetime.now().strftime("%Y-%m-%d"))

        # 时间输入
        ttk.Label(datetime_frame, text="时间:").grid(row=0, column=2, padx=5)
        self.time_entry = ttk.Entry(datetime_frame, width=10)
        self.time_entry.grid(row=0, column=3, padx=5)
        self.time_entry.insert(0, datetime.now().strftime("%H:%M"))

        # 按钮框架
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=4, column=0, columnspan=2, pady=10)

        # 添加提醒按钮
        add_button = ttk.Button(button_frame, text="添加提醒", command=self.add_reminder)
        add_button.grid(row=0, column=0, padx=5)

        # 测试提醒按钮
        test_button = ttk.Button(button_frame, text="测试提醒", command=self.test_reminder)
        test_button.grid(row=0, column=1, padx=5)

        # 提醒列表标签
        ttk.Label(main_frame, text="提醒列表:").grid(row=5, column=0, sticky=tk.W, pady=(20, 5))

        # 提醒列表框架
        list_frame = ttk.Frame(main_frame)
        list_frame.grid(row=6, column=0, columnspan=2, sticky=(tk.W, tk.E, tk.N, tk.S))

        # 创建画布和滚动条
        self.canvas = tk.Canvas(list_frame, width=460, height=300)
        scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=self.canvas.yview)
        self.scrollable_frame = ttk.Frame(self.canvas)

        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        )

        self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=scrollbar.set)

        self.canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # 状态栏
        self.status_var = tk.StringVar()
        self.status_var.set("就绪")
        status_bar = ttk.Label(main_frame, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W)
        status_bar.grid(row=7, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(10, 0))

    def add_reminder(self):
        """添加提醒"""
        content = self.content_text.get("1.0", tk.END).strip()
        date_str = self.date_entry.get().strip()
        time_str = self.time_entry.get().strip()

        if not content:
            messagebox.showwarning("警告", "请输入提醒内容！")
            return

        if not date_str or not time_str:
            messagebox.showwarning("警告", "请选择完整的日期和时间！")
            return

        try:
            # 验证日期时间格式
            reminder_time = datetime.strptime(f"{date_str} {time_str}", "%Y-%m-%d %H:%M")

            if reminder_time < datetime.now():
                messagebox.showwarning("警告", "提醒时间不能是过去的时间！")
                return

            # 保存到数据库
            self.cursor.execute(
                "INSERT INTO reminders (content, reminder_time) VALUES (?, ?)",
                (content, reminder_time.strftime("%Y-%m-%d %H:%M:%S"))
            )
            self.conn.commit()

            # 清空输入
            self.content_text.delete("1.0", tk.END)

            # 刷新列表
            self.load_reminders()

            self.status_var.set(f"提醒已添加: {content[:20]}...")

        except ValueError:
            messagebox.showerror("错误", "日期时间格式错误！请使用 YYYY-MM-DD 和 HH:MM 格式")
        except Exception as e:
            messagebox.showerror("错误", f"添加提醒失败: {str(e)}")

    def delete_reminder(self, reminder_id):
        """删除提醒"""
        try:
            self.cursor.execute("DELETE FROM reminders WHERE id = ?", (reminder_id,))
            self.conn.commit()
            self.load_reminders()
            self.status_var.set("提醒已删除")
        except Exception as e:
            messagebox.showerror("错误", f"删除提醒失败: {str(e)}")

    def load_reminders(self):
        """加载提醒列表"""
        # 清除现有列表
        for widget in self.scrollable_frame.winfo_children():
            widget.destroy()

        try:
            # 查询未完成的提醒
            self.cursor.execute(
                "SELECT id, content, reminder_time FROM reminders WHERE completed = 0 ORDER BY reminder_time"
            )
            reminders = self.cursor.fetchall()

            if not reminders:
                no_reminder_label = ttk.Label(
                    self.scrollable_frame,
                    text="暂无提醒",
                    foreground="gray"
                )
                no_reminder_label.pack(pady=20)
                return

            # 显示提醒列表
            for idx, (reminder_id, content, reminder_time) in enumerate(reminders):
                reminder_frame = ttk.Frame(self.scrollable_frame)
                reminder_frame.pack(fill=tk.X, padx=5, pady=5)

                # 提醒信息
                time_obj = datetime.strptime(reminder_time, "%Y-%m-%d %H:%M:%S")
                time_str = time_obj.strftime("%Y-%m-%d %H:%M")

                info_text = f"{time_str}\n{content}"
                info_label = ttk.Label(
                    reminder_frame,
                    text=info_text,
                    wraplength=350,
                    justify=tk.LEFT
                )
                info_label.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)

                # 删除按钮
                delete_btn = ttk.Button(
                    reminder_frame,
                    text="删除",
                    width=8,
                    command=lambda rid=reminder_id: self.delete_reminder(rid)
                )
                delete_btn.pack(side=tk.RIGHT, padx=5)

                # 添加分隔线
                if idx < len(reminders) - 1:
                    separator = ttk.Separator(self.scrollable_frame, orient='horizontal')
                    separator.pack(fill=tk.X, padx=5)

        except Exception as e:
            messagebox.showerror("错误", f"加载提醒列表失败: {str(e)}")

    def check_reminders(self):
        """后台检查提醒"""
        while True:
            try:
                # 在线程内部创建独立的数据库连接
                conn = sqlite3.connect('reminders.db')
                cursor = conn.cursor()

                current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

                # 查询需要触发的提醒
                cursor.execute(
                    "SELECT id, content FROM reminders WHERE reminder_time <= ? AND completed = 0",
                    (current_time,)
                )
                due_reminders = cursor.fetchall()

                # 关闭数据库连接，避免长时间持有
                conn.close()

                # 处理到期的提醒
                for reminder_id, content in due_reminders:
                    # 触发提醒
                    self.trigger_notification(reminder_id, content)

                    # 标记为已完成（创建新的连接）
                    conn = sqlite3.connect('reminders.db')
                    cursor = conn.cursor()
                    cursor.execute(
                        "UPDATE reminders SET completed = 1 WHERE id = ?",
                        (reminder_id,)
                    )
                    conn.commit()
                    conn.close()

                # 如果有提醒被触发，刷新列表
                if due_reminders:
                    self.root.after(0, self.load_reminders)

            except Exception as e:
                print(f"检查提醒时出错: {e}")

            # 每30秒检查一次
            time.sleep(30)

    def trigger_notification(self, reminder_id, content):
        """触发提醒通知"""
        try:
            # 播放提示音
            winsound.Beep(1000, 500)

            # 使用 Windows MessageBox 弹出通知（TOP MOST，始终在前）
            self.root.after(0, lambda: ctypes.windll.user32.MessageBoxW(
                self.root.winfo_id(), content, "提醒", 0x40
            ))

        except Exception as e:
            print(f"触发提醒通知失败: {e}")

    def test_reminder(self):
        """测试提醒功能"""
        try:
            winsound.Beep(800, 300)
            ctypes.windll.user32.MessageBoxW(
                self.root.winfo_id(), "这是一个测试通知", "测试提醒", 0x40
            )
        except Exception as e:
            messagebox.showerror("错误", f"测试提醒失败: {str(e)}")

    def on_closing(self):
        """关闭窗口时的处理"""
        if hasattr(self, 'conn'):
            self.conn.close()
        self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = ReminderApp(root)
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    root.mainloop()
