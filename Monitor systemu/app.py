import sys
import matplotlib
matplotlib.use("Qt5Agg")
import time
import psutil
import GPUtil
import wmi
import numpy as np
import getpass
import socket
import platform
import os
import collections
import shutil

from collections import deque
import matplotlib.pyplot as plt

from PyQt5.QtWidgets import (
    QApplication, QWidget, QLabel, QVBoxLayout,
    QGridLayout, QTabWidget, QMainWindow,QTextEdit,
    QProgressBar,QScrollArea, QFrame
)
from PyQt5.QtCore import QTimer, Qt
from PyQt5.QtGui import QFont
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from PyQt5.QtWidgets import QHBoxLayout

# === Monitor CPU ===
class SystemMonitor(QWidget):
    def __init__(self):
        super().__init__()
        self.data = []
        self.wmi_interface = wmi.WMI(namespace="root\\wmi")
        self.init_ui()

    def init_ui(self):
        font_title = QFont("Arial", 18)
        font_data = QFont("Consolas", 14)

        layout = QVBoxLayout()
        grid = QGridLayout()

        self.cpu_label = QLabel("Użycie CPU: ...")
        self.cpu_label.setFont(font_title)
        self.freq_label = QLabel("Taktowanie: ...")
        self.temp_label = QLabel("Temperatura CPU: ...")
        self.threads_label = QLabel(f"Wątki (logiczne): {psutil.cpu_count(logical=True)}")
        self.procs_label = QLabel("Procesy: ...")

        for label in [self.freq_label, self.temp_label, self.threads_label, self.procs_label]:
            label.setFont(font_data)

        self.canvas = FigureCanvas(Figure(facecolor='black'))
        self.ax = self.canvas.figure.add_subplot(111)
        self.setup_plot("CPU", 'lime')

        grid.addWidget(self.cpu_label, 0, 0)
        grid.addWidget(self.freq_label, 1, 0)
        grid.addWidget(self.temp_label, 2, 0)
        grid.addWidget(self.threads_label, 3, 0)
        grid.addWidget(self.procs_label, 4, 0)
        layout.addLayout(grid)
        layout.addWidget(self.canvas)
        self.setLayout(layout)
        self.setStyleSheet("background-color: black; color: white;")

        self.timer = QTimer()
        self.timer.setInterval(1000)
        self.timer.timeout.connect(self.update_stats)
        self.timer.start()

    def setup_plot(self, title, color):
        self.ax.set_facecolor('black')
        self.ax.tick_params(axis='x', colors='white')
        self.ax.tick_params(axis='y', colors='white')
        self.ax.spines['bottom'].set_color('white')
        self.ax.spines['left'].set_color('white')
        self.ax.set_title(f"Użycie {title} (%)", color='white')
        self.line, = self.ax.plot([], [], color=color)
        self.ax.set_xlim(0, 60)
        self.ax.set_ylim(0, 100)

    def get_temperature(self):
        try:
            temps = self.wmi_interface.MSAcpi_ThermalZoneTemperature()
            if temps:
                kelvin = temps[0].CurrentTemperature
                celsius = (kelvin / 10.0) - 273.15
                return f"{celsius:.1f} °C"
            else:
                return "Brak danych"
        except:
            return "Błąd WMI"

    def smooth_data(self, data):
        if len(data) < 5:
            return data
        kernel = np.ones(5) / 5
        smoothed = np.convolve(data, kernel, mode='same')
        return smoothed.tolist()

    def update_stats(self):
        cpu = psutil.cpu_percent()
        freq = psutil.cpu_freq()
        temp = self.get_temperature()
        procs = len(psutil.pids())

        self.cpu_label.setText(f"Użycie CPU: {cpu:.1f}%")
        self.freq_label.setText(f"Taktowanie: {freq.current:.2f} MHz")
        self.temp_label.setText(f"Temperatura CPU: {temp}")
        self.procs_label.setText(f"Procesy: {procs}")

        self.data.append(cpu)
        if len(self.data) > 60:
            self.data.pop(0)

        smoothed = self.smooth_data(self.data)
        self.line.set_data(list(range(len(smoothed))), smoothed)
        self.canvas.draw()


# === Monitor RAM ===
class RAMMonitor(QWidget):
    def __init__(self):
        super().__init__()
        self.max_points = 60
        self.data = []
        self.init_ui()

    def init_ui(self):
        font_title = QFont("Arial", 18)
        font_data = QFont("Consolas", 14)

        layout = QVBoxLayout()
        grid = QGridLayout()

        self.ram_label = QLabel("Użycie RAM: ...")
        self.ram_label.setFont(font_title)

        self.total_label = QLabel("Całkowita pamięć: ...")
        self.available_label = QLabel("Dostępna pamięć: ...")
        self.used_label = QLabel("Używana pamięć: ...")

        for label in [self.total_label, self.available_label, self.used_label]:
            label.setFont(font_data)

        self.canvas = FigureCanvas(Figure(facecolor='black'))
        self.ax = self.canvas.figure.add_subplot(111)
        self.ax.set_facecolor('black')
        self.ax.tick_params(axis='x', colors='white')
        self.ax.tick_params(axis='y', colors='white')
        self.ax.spines['bottom'].set_color('white')
        self.ax.spines['left'].set_color('white')
        self.ax.set_title("Użycie RAM (%)", color='white')
        self.ax.set_ylim(0, 100)
        self.ax.set_xlim(0, self.max_points - 1)

        self.line, = self.ax.plot([], [], color='cyan')

        grid.addWidget(self.ram_label, 0, 0)
        grid.addWidget(self.total_label, 1, 0)
        grid.addWidget(self.available_label, 2, 0)
        grid.addWidget(self.used_label, 3, 0)

        layout.addLayout(grid)
        layout.addWidget(self.canvas)
        self.setLayout(layout)
        self.setStyleSheet("background-color: black; color: white;")

        self.timer = QTimer()
        self.timer.setInterval(1000)
        self.timer.timeout.connect(self.update_stats)
        self.timer.start()

    def update_stats(self):
        mem = psutil.virtual_memory()
        percent = mem.percent
        total = mem.total / (1024 ** 3)
        available = mem.available / (1024 ** 3)
        used = mem.used / (1024 ** 3)

        self.ram_label.setText(f"Użycie RAM: {percent:.1f}%")
        self.total_label.setText(f"Całkowita pamięć: {total:.2f} GB")
        self.available_label.setText(f"Dostępna pamięć: {available:.2f} GB")
        self.used_label.setText(f"Używana pamięć: {used:.2f} GB")

        if len(self.data) >= self.max_points:
            self.data.pop(0)
        self.data.append(percent)

        x_vals = list(range(len(self.data)))
        self.line.set_data(x_vals, self.data)

        self.ax.set_xlim(0, self.max_points - 1)
        self.ax.set_ylim(0, 100)
        self.canvas.draw()

# === Monitor GPU ===
class GPUMonitor(QWidget):
    def __init__(self):
        super().__init__()
        self.data = []
        self.init_ui()

    def init_ui(self):
        font_title = QFont("Arial", 18)
        font_data = QFont("Consolas", 14)

        layout = QVBoxLayout()
        grid = QGridLayout()

        self.gpu_label = QLabel("Użycie GPU: ...")
        self.gpu_label.setFont(font_title)

        self.temp_label = QLabel("Temperatura GPU: ...")
        self.mem_total_label = QLabel("Pamięć GPU - całkowita: ...")
        self.mem_used_label = QLabel("Pamięć GPU - używana: ...")
        self.mem_free_label = QLabel("Pamięć GPU - wolna: ...")

        for label in [self.temp_label, self.mem_total_label, self.mem_used_label, self.mem_free_label]:
            label.setFont(font_data)

        self.canvas = FigureCanvas(Figure(facecolor='black'))
        self.ax = self.canvas.figure.add_subplot(111)
        self.setup_plot("GPU", 'orange')

        grid.addWidget(self.gpu_label, 0, 0)
        grid.addWidget(self.temp_label, 1, 0)
        grid.addWidget(self.mem_total_label, 2, 0)
        grid.addWidget(self.mem_used_label, 3, 0)
        grid.addWidget(self.mem_free_label, 4, 0)

        layout.addLayout(grid)
        layout.addWidget(self.canvas)
        self.setLayout(layout)
        self.setStyleSheet("background-color: black; color: white;")

        self.timer = QTimer()
        self.timer.setInterval(1000)
        self.timer.timeout.connect(self.update_stats)
        self.timer.start()

    def setup_plot(self, title, color):
        self.ax.set_facecolor('black')
        self.ax.tick_params(axis='x', colors='white')
        self.ax.tick_params(axis='y', colors='white')
        self.ax.spines['bottom'].set_color('white')
        self.ax.spines['left'].set_color('white')
        self.ax.set_title(f"Użycie {title} (%)", color='white')
        self.line, = self.ax.plot([], [], color=color)
        self.ax.set_xlim(0, 60)
        self.ax.set_ylim(0, 100)

    def smooth_data(self, data):
        if len(data) < 5:
            return data
        kernel = np.ones(5) / 5
        smoothed = np.convolve(data, kernel, mode='same')
        return smoothed.tolist()

    def update_stats(self):
        gpus = GPUtil.getGPUs()
        if not gpus:
            self.gpu_label.setText("Brak danych GPU")
            return

        gpu = gpus[0]
        load = gpu.load * 100
        temp = gpu.temperature
        mem_total = gpu.memoryTotal
        mem_used = gpu.memoryUsed
        mem_free = gpu.memoryFree

        self.gpu_label.setText(f"Użycie GPU: {load:.1f}%")
        self.temp_label.setText(f"Temperatura GPU: {temp} °C")
        self.mem_total_label.setText(f"Pamięć całkowita: {mem_total:.1f} MB")
        self.mem_used_label.setText(f"Pamięć używana: {mem_used:.1f} MB")
        self.mem_free_label.setText(f"Pamięć wolna: {mem_free:.1f} MB")

        self.data.append(load)
        if len(self.data) > 60:
            self.data.pop(0)

        smoothed = self.smooth_data(self.data)
        self.line.set_data(list(range(len(smoothed))), smoothed)
        self.canvas.draw()

# === Monitor zużycia procentowego dysków ===

class DiscUsageTab(QWidget):
    def __init__(self):
        super().__init__()

        self.setStyleSheet("background-color: black; color: white;")

        self.layout = QVBoxLayout(self)

        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_content = QWidget()
        self.scroll_layout = QVBoxLayout(self.scroll_content)

        self.scroll_content.setLayout(self.scroll_layout)
        self.scroll_area.setWidget(self.scroll_content)

        self.layout.addWidget(self.scroll_area)

        self.progress_bars = {}
        self.labels = {}
        self.io_labels = {}
        
        self.init_disks()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_data)
        self.timer.start(1000)

    def init_disks(self):
        self.partitions = psutil.disk_partitions()

        for partition in self.partitions:
            mountpoint = partition.mountpoint

            label_title = QLabel(f"{mountpoint} ({partition.device})", self)
            label_title.setStyleSheet("color: white;")

            progress_bar = QProgressBar()
            label = QLabel()
            io_label = QLabel()

            label.setStyleSheet("color: white;")
            io_label.setStyleSheet("color: white;")

            progress_bar.setStyleSheet("""
                QProgressBar {
                    background-color: #1e1e1e;
                    color: white;
                    border: 1px solid white;
                    text-align: center;
                    font-weight: bold;
                }
                QProgressBar::chunk {
                    background-color: #00cc00;
                }
            """)
            progress_bar.setAlignment(Qt.AlignCenter)
            progress_bar.setTextVisible(True)

            self.scroll_layout.addWidget(label_title)
            self.scroll_layout.addWidget(progress_bar)
            self.scroll_layout.addWidget(label)
            self.scroll_layout.addWidget(io_label)

            self.progress_bars[mountpoint] = progress_bar
            self.labels[mountpoint] = label
            self.io_labels[mountpoint] = io_label

    def update_data(self):
        c = wmi.WMI()
        try:
            disk_perf = c.Win32_PerfFormattedData_PerfDisk_LogicalDisk()
        except Exception as e:
            print("Błąd WMI:", e)
            return

        for partition in self.partitions:
            mountpoint = partition.mountpoint
            try:
                usage = psutil.disk_usage(mountpoint)
            except PermissionError:
                continue

            total = usage.total
            used = usage.used
            percent = usage.percent

            self.progress_bars[mountpoint].setValue(int(percent))
            self.labels[mountpoint].setText(f"{used / (1024**3):.1f} GB / {total / (1024**3):.1f} GB ({percent}%)")

            device_letter = mountpoint.strip("\\").upper()

            matched_disk = next((d for d in disk_perf if d.Name.upper() == device_letter), None)

            if matched_disk:
                try:
                    read_kbps = float(matched_disk.DiskReadBytesPerSec) / 1024
                    write_kbps = float(matched_disk.DiskWriteBytesPerSec) / 1024
                    self.io_labels[mountpoint].setText(
                        f"Odczyt: {read_kbps:.1f} KB/s, Zapis: {write_kbps:.1f} KB/s"
                    )
                except (ValueError, AttributeError):
                    self.io_labels[mountpoint].setText("Błąd danych I/O")
            else:
                self.io_labels[mountpoint].setText("Brak danych I/O")

# === Monitor dysków ===

class DiscMonitor(QWidget):
    def __init__(self):
        super().__init__()

        self.layout = QVBoxLayout(self)
        self.max_data_length = 60
        self.previous_data = {}

        self.figure, self.ax = plt.subplots(figsize=(8, 5))
        self.figure.patch.set_facecolor('black')
        self.ax.set_facecolor('black')
        self.ax.tick_params(axis='x', colors='white')
        self.ax.tick_params(axis='y', colors='white')
        self.ax.set_title("Transfer dysku (KB/s)", color='white')
        self.ax.set_xlabel("Czas (s)", color='white')
        self.ax.set_ylabel("Transfer (KB/s)", color='white')

        self.canvas = FigureCanvas(self.figure)
        self.layout.addWidget(self.canvas)

        self.update_timer = QTimer()
        self.update_timer.timeout.connect(self.update_data)
        self.update_timer.start(1000)

        self.colors = [
            'lime', 'green', 'aqua', 'cyan', 'magenta', 'yellow',
            'limegreen', 'mediumspringgreen', 'turquoise', 'orchid'
        ]

        self.start_time = time.time()

    def update_data(self):
        try:
            c = wmi.WMI()
            disk_perf = c.Win32_PerfFormattedData_PerfDisk_LogicalDisk()
            current_time = time.time() - self.start_time

            for disk in disk_perf:
                name = disk.Name
                if name == "_Total" or name.startswith("HarddiskVolume"):
                    continue

                try:
                    read_kbps = float(disk.DiskReadBytesPerSec) / 1024
                    write_kbps = float(disk.DiskWriteBytesPerSec) / 1024
                except (ValueError, AttributeError):
                    continue

                if name not in self.previous_data:
                    self.previous_data[name] = {
                        'read': deque([0]*self.max_data_length, maxlen=self.max_data_length),
                        'write': deque([0]*self.max_data_length, maxlen=self.max_data_length),
                        'time': deque([i - self.max_data_length + 1 for i in range(self.max_data_length)], maxlen=self.max_data_length)
                    }

                self.previous_data[name]['read'].append(read_kbps)
                self.previous_data[name]['write'].append(write_kbps)
                self.previous_data[name]['time'].append(current_time)

            self.ax.clear()
            self.ax.set_facecolor('black')
            self.ax.tick_params(axis='x', colors='white')
            self.ax.tick_params(axis='y', colors='white')
            self.ax.set_title("Transfer dysku (KB/s)", color='white')
            self.ax.set_xlabel("Czas (s)", color='white')
            self.ax.set_ylabel("Transfer (KB/s)", color='white')

            lines = []
            labels = []

            for i, (disk, data) in enumerate(self.previous_data.items()):
                color_read = self.colors[(2*i) % len(self.colors)]
                color_write = self.colors[(2*i+1) % len(self.colors)]

                line_read, = self.ax.plot(list(data['time']), list(data['read']), label=f"{disk}: odczyt", color=color_read)
                line_write, = self.ax.plot(list(data['time']), list(data['write']), label=f"{disk}: zapis", linestyle='--', color=color_write)

                lines.extend([line_read, line_write])
                labels.extend([f"{disk}: odczyt", f"{disk}: zapis"])

            self.ax.legend(lines, labels, loc='center left', bbox_to_anchor=(1, 0.5), fontsize='small', facecolor='black', labelcolor='white')
            self.canvas.draw()

        except Exception as e:
            print(f"Błąd podczas aktualizacji danych dysku: {e}")


# === Monitor sieci ===S
class NetworkMonitor(QWidget):
    def __init__(self):
        super().__init__()
        self.data_sent = []
        self.data_recv = []
        self.interface = self.get_primary_interface()
        self.prev_stats = psutil.net_io_counters(pernic=True)
        self.init_ui()

    def get_primary_interface(self):
        stats = psutil.net_if_stats()
        for name, iface in stats.items():
            if iface.isup and not name.lower().startswith('loopback') and not name.lower().startswith('lo'):
                return name
        return "Nieznany interfejs"

    def init_ui(self):
        font_title = QFont("Arial", 18)
        font_data = QFont("Consolas", 14)

        layout = QVBoxLayout()
        grid = QGridLayout()

        self.interface_label = QLabel(f"Karta sieciowa: {self.interface}")
        self.interface_label.setFont(font_data)

        self.sent_label = QLabel("Wysłano: ... KB/s")
        self.recv_label = QLabel("Pobrano: ... KB/s")
        self.sent_label.setFont(font_title)
        self.recv_label.setFont(font_title)

        self.canvas = FigureCanvas(Figure(facecolor='black'))
        self.ax = self.canvas.figure.add_subplot(111)
        self.ax.set_facecolor('black')
        self.ax.tick_params(axis='x', colors='white')
        self.ax.tick_params(axis='y', colors='white')
        self.ax.spines['bottom'].set_color('white')
        self.ax.spines['left'].set_color('white')
        self.ax.set_title("Sieć (KB/s)", color='white')
        self.line_sent, = self.ax.plot([], [], label='Wysłano', color='orange')
        self.line_recv, = self.ax.plot([], [], label='Pobrano', color='lime')
        self.ax.legend(loc='upper right', fontsize=9, facecolor='black', labelcolor='white')
        self.ax.set_xlim(0, 60)

        grid.addWidget(self.interface_label, 0, 0)
        grid.addWidget(self.sent_label, 1, 0)
        grid.addWidget(self.recv_label, 2, 0)

        layout.addLayout(grid)
        layout.addWidget(self.canvas)
        self.setLayout(layout)
        self.setStyleSheet("background-color: black; color: white;")

        self.timer = QTimer()
        self.timer.setInterval(1000)
        self.timer.timeout.connect(self.update_stats)
        self.timer.start()

    def update_stats(self):
        current = psutil.net_io_counters(pernic=True)
        if self.interface not in current or self.interface not in self.prev_stats:
            return

        sent = (current[self.interface].bytes_sent - self.prev_stats[self.interface].bytes_sent) / 1024
        recv = (current[self.interface].bytes_recv - self.prev_stats[self.interface].bytes_recv) / 1024

        self.sent_label.setText(f"Wysłano: {sent:.1f} KB/s")
        self.recv_label.setText(f"Pobrano: {recv:.1f} KB/s")

        self.data_sent.append(sent)
        self.data_recv.append(recv)

        if len(self.data_sent) > 60:
            self.data_sent.pop(0)
            self.data_recv.pop(0)

        x = list(range(len(self.data_sent)))
        self.line_sent.set_data(x, self.data_sent)
        self.line_recv.set_data(x, self.data_recv)

        self.ax.set_xlim(0, 60)
        max_y = max(max(self.data_sent + self.data_recv), 1)
        self.ax.set_ylim(0, max(100, max_y * 1.2))
        self.canvas.draw()
        self.prev_stats = current

# === Platforma ===

class Platforma(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout()
        self.info_box = QTextEdit()
        self.info_box.setReadOnly(True)
        layout.addWidget(QLabel("Informacje o systemie:"))
        layout.addWidget(self.info_box)
        self.setLayout(layout)
        self.update_info()  

    def update_info(self):  
        import wmi
        import platform, socket, getpass

        c = wmi.WMI()
        try:
            system_info = c.Win32_ComputerSystem()[0]
            bios_info = c.Win32_BIOS()[0]
            baseboard_info = c.Win32_BaseBoard()[0]
            cpu_info = c.Win32_Processor()[0]
        except Exception as e:
            system_info = bios_info = baseboard_info = cpu_info = None

        info = {
            "System operacyjny": platform.system(),
            "Wersja systemu": platform.version(),
            "Wydanie": platform.release(),
            "Architektura": platform.machine(),
            "Nazwa hosta": socket.gethostname(),
            "Użytkownik": getpass.getuser(),
        }

        if cpu_info:
            info["Procesor"] = cpu_info.Name.strip()

        if system_info:
            info["Producent systemu"] = system_info.Manufacturer
            info["Model systemu"] = system_info.Model

        if bios_info:
            info["Wersja BIOS"] = bios_info.SMBIOSBIOSVersion
            info["Producent BIOS"] = bios_info.Manufacturer
            info["Data BIOS"] = bios_info.ReleaseDate

        if baseboard_info:
            info["Płyta główna"] = baseboard_info.Product
            info["Producent płyty głównej"] = baseboard_info.Manufacturer
            info["Numer seryjny płyty"] = baseboard_info.SerialNumber

        output = "\n".join(f"{key}: {value}" for key, value in info.items())
        self.info_box.setText(output)
        self.info_box.setStyleSheet("QTextEdit { background-color: black; color: white; font-size: 14pt; }")


class SystemOverview(QWidget):
    def __init__(self):
        super().__init__()

        layout = QVBoxLayout()
        layout.setSpacing(10)

        # Styl: czarne tło, biały tekst
        self.setStyleSheet("background-color: black; color: white;")

        font = QFont("Arial", 14)

        # CPU
        self.cpu_name = QLabel(f"CPU: {self.get_cpu_name()}")
        self.cpu_label = QLabel()
        self.cpu_name.setFont(font)
        self.cpu_label.setFont(font)
        layout.addWidget(self.cpu_name)
        layout.addWidget(self.cpu_label)

        # RAM
        self.ram_label = QLabel()
        self.ram_label.setFont(font)
        layout.addWidget(QLabel("RAM:"))
        layout.itemAt(layout.count()-1).widget().setFont(font)
        layout.addWidget(self.ram_label)

        # GPU
        self.gpu_name = QLabel(f"GPU: {self.get_gpu_name()}")
        self.gpu_label = QLabel()
        self.gpu_name.setFont(font)
        self.gpu_label.setFont(font)
        layout.addWidget(self.gpu_name)
        layout.addWidget(self.gpu_label)

        # Sieć
        self.interface = self.get_primary_interface()
        self.net_interface_label = QLabel(f"Karta sieciowa: {self.interface}")
        self.net_label = QLabel()
        self.net_interface_label.setFont(font)
        self.net_label.setFont(font)
        layout.addWidget(self.net_interface_label)
        layout.addWidget(self.net_label)

        self.setLayout(layout)

        # Inicjalizacja czasu i wartości sieci
        self.last_time = time.time()
        net = psutil.net_io_counters(pernic=True).get(self.interface, None)
        self.last_sent = net.bytes_sent if net else 0
        self.last_recv = net.bytes_recv if net else 0

        self.timer = QTimer()
        self.timer.timeout.connect(self.update_data)
        self.timer.start(1000)

    def get_primary_interface(self):
        stats = psutil.net_if_stats()
        for name, iface in stats.items():
            if iface.isup and not name.lower().startswith('loopback') and not name.lower().startswith('lo'):
                return name
        return "Nieznany interfejs"

    def get_cpu_name(self):
        try:
            c = wmi.WMI()
            for processor in c.Win32_Processor():
                return processor.Name.strip()
        except:
            return "Nieznany CPU"

    def get_gpu_name(self):
        try:
            gpus = GPUtil.getGPUs()
            if gpus:
                return gpus[0].name
            else:
                return "Brak GPU"
        except:
            return "Nieznany GPU"

    def update_data(self):
        # CPU
        cpu_usage = psutil.cpu_percent()
        self.cpu_label.setText(f"Użycie CPU: {cpu_usage:.1f}%")

        # RAM
        mem = psutil.virtual_memory()
        used = mem.used / (1024**3)
        total = mem.total / (1024**3)
        self.ram_label.setText(f"{used:.1f} GB / {total:.1f} GB ({mem.percent:.1f}%)")

        # GPU
        try:
            gpus = GPUtil.getGPUs()
            if gpus:
                gpu = gpus[0]
                self.gpu_label.setText(f"Użycie: {gpu.load*100:.1f}%, Temp: {gpu.temperature}°C")
            else:
                self.gpu_label.setText("Brak danych GPU")
        except:
            self.gpu_label.setText("GPU niedostępny")

        # Sieć
        current = psutil.net_io_counters(pernic=True).get(self.interface, None)
        if current is None:
            self.net_label.setText("Brak danych sieciowych")
            return

        current_time = time.time()
        duration = current_time - self.last_time

        sent_speed = (current.bytes_sent - self.last_sent) / duration / (1024 * 1024)  # MB/s
        recv_speed = (current.bytes_recv - self.last_recv) / duration / (1024 * 1024)  # MB/s

        self.net_label.setText(f"Wysyłanie: {sent_speed:.2f} MB/s, Pobieranie: {recv_speed:.2f} MB/s")

        self.last_time = current_time
        self.last_sent = current.bytes_sent
        self.last_recv = current.bytes_recv


# === Główne okno z zakładkami ===
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Monitor systemu")
        self.setGeometry(100, 100, 1155, 800)
        
        tab_style = """
        QTabWidget {
            background: #000000;
            border: 1px solid #444444;
        }
        QTabWidget::pane {
            border: 1px solid #444444;
            background: #000000;
            margin: 0px;
            padding: 0px;
        }
        QTabBar::tab {
            background: #111111;
            color: #ffffff;
            padding: 12px 20px;
            margin-right: 2px;
            border: 1px solid #444444;
            border-bottom: none;
            font-size: 14px;
            min-width: 100px;
        }
        QTabBar::tab:selected {
            background: #222222;
            border-color: #555555;
            font-weight: bold;
        }
        QTabBar::tab:hover {
            background: #333333;
        }
        """
        
        self.tabs = QTabWidget()
        self.tabs.setStyleSheet(tab_style)
        self.setCentralWidget(self.tabs)

        # Dodawanie zakładek
        self.tabs.addTab(SystemMonitor(), "CPU")
        self.tabs.addTab(RAMMonitor(), "RAM")
        self.tabs.addTab(GPUMonitor(), "GPU")
        self.tabs.addTab(DiscMonitor(), "Dyski")
        self.tabs.addTab(DiscUsageTab(), "Dyski (%)")
        self.tabs.addTab(NetworkMonitor(), "Sieć")
        self.tabs.addTab(SystemOverview(), "Podsumowanie")
        self.tabs.addTab(Platforma(), "Platforma")

        # Ustawienie większych marginesów
        self.tabs.setContentsMargins(10, 10, 10, 10)

# === Uruchomienie aplikacji ===
if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())



   #pip install matplotlib psutil GPUtil wmi numpy PyQt5 time pywin32