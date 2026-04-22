import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import subprocess
import re
import threading
import json
import os

class DockerMiniApp:
    def __init__(self, root):
        self.root = root
        self.root.title("DockerMini Manager")
        self.root.geometry("900x700")
        
        if not self.check_docker():
            messagebox.showerror("Ошибка", "Docker не найден. Убедитесь, что он установлен и доступен в PATH.")
            return

        self.docker_version = self.get_docker_version()
        
        self.file_path_var = tk.StringVar()
        self.image_name_var = tk.StringVar(value="my-app:latest")
        self.tag_var = tk.StringVar()
        self.run_image_var = tk.StringVar(value="nginx:alpine")
        self.container_name_var = tk.StringVar()
        self.port_var = tk.StringVar(value="8080:80")
        self.env_var = tk.StringVar()
        self.pull_image_var = tk.StringVar(value="ubuntu:22.04")
        self.target_id_var = tk.StringVar()
        
        self.setup_ui()
        self.update_container_list()

    def check_docker(self):
        try:
            subprocess.run(["docker", "--version"], capture_output=True, check=True)
            return True
        except FileNotFoundError:
            return False

    def get_docker_version(self):
        try:
            result = subprocess.run(["docker", "version", "-f", "{{.Server.Version}}"], 
                                    capture_output=True, text=True, check=True)
            return result.stdout.strip()
        except Exception:
            return "Unknown"

    def setup_ui(self):
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.N, tk.S, tk.E, tk.W))
        
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        
        control_frame = ttk.LabelFrame(main_frame, text="Конструктор команды", padding="5")
        control_frame.grid(row=0, column=0, sticky=(tk.N, tk.S, tk.E), padx=(0, 5))
        
        ttk.Label(control_frame, text="Операция:").grid(row=0, column=0, sticky=tk.W, pady=2)
        self.action_var = tk.StringVar(value="build")
        action_combo = ttk.Combobox(control_frame, textvariable=self.action_var, values=["build", "run", "pull", "rm_image", "stop", "rm_container"], state="readonly", width=20)
        action_combo.grid(row=1, column=0, sticky=tk.W, pady=2)
        action_combo.bind("<<ComboboxSelected>>", self.on_action_change)
        
        self.inputs_frame = ttk.Frame(control_frame)
        self.inputs_frame.grid(row=2, column=0, sticky=(tk.N, tk.E, tk.W), pady=5)
        
        self.init_build_inputs()

        ttk.Label(control_frame, text="Генерируемая команда:").grid(row=3, column=0, sticky=tk.W, pady=(10, 2))
        self.cmd_text = tk.Text(control_frame, height=4, width=40, state='disabled', bg="#f0f0f0", font=("Consolas", 9))
        self.cmd_text.grid(row=4, column=0, sticky=(tk.N, tk.E, tk.W), pady=2)
        
        btn_frame = ttk.Frame(control_frame)
        btn_frame.grid(row=5, column=0, sticky=tk.W, pady=5)
        
        ttk.Button(btn_frame, text="Сгенерировать", command=self.generate_command).grid(row=0, column=0, padx=2)
        ttk.Button(btn_frame, text="Запустить", command=self.execute_command).grid(row=0, column=1, padx=2)
        ttk.Button(btn_frame, text="Копировать", command=self.copy_command).grid(row=0, column=2, padx=2)

        right_frame = ttk.Frame(main_frame)
        right_frame.grid(row=0, column=1, sticky=(tk.N, tk.S, tk.E, tk.W))
        right_frame.columnconfigure(0, weight=1)
        right_frame.rowconfigure(0, weight=1)
        
        term_label = ttk.Label(right_frame, text="Терминал (Вывод):")
        term_label.grid(row=0, column=0, sticky=tk.W)
        
        self.terminal = scrolledtext.ScrolledText(right_frame, wrap=tk.WORD, font=("Consolas", 10), bg="#1e1e1e", fg="#d4d4d4")
        self.terminal.grid(row=1, column=0, sticky=(tk.N, tk.S, tk.E, tk.W), pady=(0, 5))
        
        list_frame = ttk.LabelFrame(right_frame, text="Активные контейнеры (ps)", padding="5")
        list_frame.grid(row=2, column=0, sticky=(tk.N, tk.S, tk.E, tk.W))
        list_frame.columnconfigure(0, weight=1)
        list_frame.rowconfigure(1, weight=1)
        
        columns = ("ID", "Name", "Status", "Ports")
        self.container_tree = ttk.Treeview(list_frame, columns=columns, show="headings", height=8)
        
        self.container_tree.heading("ID", text="ID")
        self.container_tree.heading("Name", text="Имя")
        self.container_tree.heading("Status", text="Статус")
        self.container_tree.heading("Ports", text="Порты")
        
        self.container_tree.column("ID", width=60)
        self.container_tree.column("Name", width=150)
        self.container_tree.column("Status", width=120)
        self.container_tree.column("Ports", width=100)
        
        self.container_tree.grid(row=1, column=0, sticky=(tk.N, tk.S, tk.E, tk.W))
        
        cont_btn_frame = ttk.Frame(list_frame)
        cont_btn_frame.grid(row=2, column=0, sticky=tk.W, pady=5)
        
        ttk.Button(cont_btn_frame, text="Обновить список", command=self.update_container_list).grid(row=0, column=0, padx=2)
        ttk.Button(cont_btn_frame, text="Остановить выбранный", command=self.stop_selected_container).grid(row=0, column=1, padx=2)
        ttk.Button(cont_btn_frame, text="Удалить выбранный", command=self.rm_selected_container).grid(row=0, column=2, padx=2)

        status_bar = ttk.Label(self.root, text=f"Docker Version: {self.docker_version}", relief=tk.SUNKEN, anchor=tk.W)
        status_bar.grid(row=1, column=0, sticky=(tk.N, tk.S, tk.E, tk.W))
        self.root.rowconfigure(1, weight=0)

    def init_build_inputs(self):
        for widget in self.inputs_frame.winfo_children():
            widget.destroy()
        
        row_idx = 0
        
        if self.action_var.get() == "build":
            ttk.Label(self.inputs_frame, text="Файл Dockerfile:").grid(row=row_idx, column=0, sticky=tk.W)
            self.file_path_var = tk.StringVar()
            entry = ttk.Entry(self.inputs_frame, textvariable=self.file_path_var, width=30)
            entry.grid(row=row_idx, column=1, sticky=(tk.E, tk.W), padx=5)
            ttk.Button(self.inputs_frame, text="Обзор...", command=lambda: self.browse_file(self.file_path_var)).grid(row=row_idx, column=2)
            
            row_idx += 1
            
            ttk.Label(self.inputs_frame, text="Имя образа:").grid(row=row_idx, column=0, sticky=tk.W)
            self.image_name_var = tk.StringVar(value="my-app:latest")
            ttk.Entry(self.inputs_frame, textvariable=self.image_name_var, width=30).grid(row=row_idx, column=1, sticky=(tk.E, tk.W), padx=5)
            
            row_idx += 1
            ttk.Label(self.inputs_frame, text="Тег (необязательно):").grid(row=row_idx, column=0, sticky=tk.W)
            self.tag_var = tk.StringVar()
            ttk.Entry(self.inputs_frame, textvariable=self.tag_var, width=30).grid(row=row_idx, column=1, sticky=(tk.E, tk.W), padx=5)

        elif self.action_var.get() == "run":
            ttk.Label(self.inputs_frame, text="Имя образа:").grid(row=row_idx, column=0, sticky=tk.W)
            self.run_image_var = tk.StringVar(value="nginx:alpine")
            ttk.Entry(self.inputs_frame, textvariable=self.run_image_var, width=30).grid(row=row_idx, column=1, sticky=(tk.E, tk.W), padx=5)
            
            row_idx += 1
            ttk.Label(self.inputs_frame, text="Имя контейнера:").grid(row=row_idx, column=0, sticky=tk.W)
            self.container_name_var = tk.StringVar()
            ttk.Entry(self.inputs_frame, textvariable=self.container_name_var, width=30).grid(row=row_idx, column=1, sticky=(tk.E, tk.W), padx=5)
            
            row_idx += 1
            ttk.Label(self.inputs_frame, text="Порт (host:container):").grid(row=row_idx, column=0, sticky=tk.W)
            self.port_var = tk.StringVar(value="8080:80")
            ttk.Entry(self.inputs_frame, textvariable=self.port_var, width=30).grid(row=row_idx, column=1, sticky=(tk.E, tk.W), padx=5)
            
            row_idx += 1
            ttk.Label(self.inputs_frame, text="Переменные окружения (KEY=VALUE; KEY=VALUE):").grid(row=row_idx, column=0, sticky=tk.W)
            self.env_var = tk.StringVar()
            ttk.Entry(self.inputs_frame, textvariable=self.env_var, width=30).grid(row=row_idx, column=1, sticky=(tk.E, tk.W), padx=5)
            
            row_idx += 1
            ttk.Checkbutton(self.inputs_frame, text="Детачмент (-d)", variable=tk.BooleanVar()).grid(row=row_idx, column=0, sticky=tk.W)

        elif self.action_var.get() == "pull":
            ttk.Label(self.inputs_frame, text="Имя образа:").grid(row=row_idx, column=0, sticky=tk.W)
            self.pull_image_var = tk.StringVar(value="ubuntu:22.04")
            ttk.Entry(self.inputs_frame, textvariable=self.pull_image_var, width=30).grid(row=row_idx, column=1, sticky=(tk.E, tk.W), padx=5)

        elif self.action_var.get() in ["rm_image", "stop", "rm_container"]:
            ttk.Label(self.inputs_frame, text="ID или Имя:").grid(row=row_idx, column=0, sticky=tk.W)
            self.target_id_var = tk.StringVar()
            ttk.Entry(self.inputs_frame, textvariable=self.target_id_var, width=30).grid(row=row_idx, column=1, sticky=(tk.E, tk.W), padx=5)

    def on_action_change(self, event=None):
        self.init_build_inputs()
        self.generate_command()

    def browse_file(self, var):
        filename = filedialog.askopenfilename(
            title="Выберите Dockerfile", 
            filetypes=[("Все файлы", "*.*")]
        )
        
        if filename:
            var.set(filename)

    def generate_command(self):
        action = self.action_var.get()
        cmd_parts = ["docker"]
        
        if action == "build":
            f_path = self.file_path_var.get()
            img_name = self.image_name_var.get()
            tag = self.tag_var.get()
            if not f_path:
                self.log_terminal("Ошибка: Не указан путь к Dockerfile")
                return
            cmd_parts.extend(["build", "-t", img_name, "."])
            if tag:
                 pass 

        elif action == "run":
            img = self.run_image_var.get()
            name = self.container_name_var.get()
            port = self.port_var.get()
            envs = self.env_var.get()
            
            cmd_parts.append("run")
            if name:
                cmd_parts.extend(["--name", name])
            if port:
                cmd_parts.extend(["-p", port])
            if envs:
                for e in envs.split(";"):
                    if "=" in e:
                        k, v = e.split("=", 1)
                        cmd_parts.extend(["-e", f"{k}={v}"])
            cmd_parts.append(img)
            
        elif action == "pull":
            img = self.pull_image_var.get()
            cmd_parts.extend(["pull", img])
            
        elif action == "rm_image":
            target = self.target_id_var.get()
            cmd_parts.extend(["rmi", target])
            
        elif action == "stop":
            target = self.target_id_var.get()
            cmd_parts.extend(["stop", target])
            
        elif action == "rm_container":
            target = self.target_id_var.get()
            cmd_parts.extend(["rm", target])

        full_cmd = " ".join(cmd_parts)
        
        self.cmd_text.config(state='normal')
        self.cmd_text.delete(1.0, tk.END)
        self.cmd_text.insert(tk.END, full_cmd)
        self.cmd_text.config(state='disabled')
        
        self.log_terminal(f"Команда сформирована: {full_cmd}")

    def execute_command(self):
        cmd_str = self.cmd_text.get("1.0", tk.END).strip()
        if not cmd_str or cmd_str.startswith("docker"):
            parts = cmd_str.split()
        else:
            parts = cmd_str.split()

        if len(parts) < 2:
            self.log_terminal("Некорректная команда")
            return

        self.log_terminal(f"> Запуск: {' '.join(parts)}")
        
        def run_in_thread():
            try:
                process = subprocess.Popen(parts, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
                
                for line in iter(process.stdout.readline, ''):
                    if line:
                        self.root.after(0, lambda l=line: self.log_terminal(l.rstrip()))
                
                process.wait()
                self.root.after(0, self.update_container_list)
                
            except Exception as e:
                self.root.after(0, lambda err=str(e): self.log_terminal(f"Ошибка выполнения: {err}"))

        threading.Thread(target=run_in_thread, daemon=True).start()

    def log_terminal(self, message):
        self.terminal.insert(tk.END, message + "\n")
        self.terminal.see(tk.END)

    def copy_command(self):
        cmd = self.cmd_text.get("1.0", tk.END).strip()
        self.root.clipboard_clear()
        self.root.clipboard_append(cmd)
        self.log_terminal("Команда скопирована в буфер обмена")

    def update_container_list(self):
        for item in self.container_tree.get_children():
            self.container_tree.delete(item)
            
        try:
            cmd = ["docker", "ps", "-a", "--format", "{{.ID}}\t{{.Names}}\t{{.Status}}\t{{.Ports}}"]
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            
            lines = result.stdout.strip().split('\n')
            for line in lines:
                if line:
                    parts = line.split('\t')
                    if len(parts) >= 4:
                        self.container_tree.insert("", tk.END, values=(parts[0][:12], parts[1], parts[2], parts[3]))
        except Exception as e:
            self.log_terminal(f"Ошибка обновления списка: {e}")

    def stop_selected_container(self):
        selection = self.container_tree.selection()
        if not selection:
            messagebox.showwarning("Внимание", "Выберите контейнер")
            return
        
        item = self.container_tree.item(selection[0])
        container_id = item['values'][0]
        
        msg = f"Остановить контейнер {container_id}?"
        if messagebox.askyesno("Подтверждение", msg):
            self.action_var.set("stop")
            self.target_id_var.set(container_id)
            self.generate_command()
            self.execute_command()

    def rm_selected_container(self):
        selection = self.container_tree.selection()
        if not selection:
            messagebox.showwarning("Внимание", "Выберите контейнер")
            return
        
        item = self.container_tree.item(selection[0])
        container_id = item['values'][0]
        
        msg = f"Удалить контейнер {container_id}? Это действие необратимо."
        if messagebox.askyesno("Подтверждение", msg):
            self.action_var.set("rm_container")
            self.target_id_var.set(container_id)
            self.generate_command()
            self.execute_command()

if __name__ == "__main__":
    root = tk.Tk()
    app = DockerMiniApp(root)
    root.mainloop()