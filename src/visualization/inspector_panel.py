"""Tkinter companion panel for the live native SUMO view."""

import tkinter as tk
from tkinter import ttk


class InspectorPanel:
    def __init__(self):
        try:
            self.root = tk.Tk()
        except tk.TclError as error:
            raise RuntimeError(str(error)) from error
        self.root.title("Lead-vehicle inspector")
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        panel = ttk.Frame(self.root, padding=16)
        panel.pack(fill="both", expand=True)
        self.values = tk.StringVar(value="Waiting for traffic")
        ttk.Label(panel, textvariable=self.values, justify="left", font="TkFixedFont").pack(anchor="w")

    def show(self, reading):
        if self.root is None:
            return
        text = [f"{reading['dataset']}  ·  {reading['scenario']}", f"Time   {reading['time_s']:.1f} s"]
        if reading["reference_id"] is None:
            text.append("Waiting for reference vehicle")
        else:
            text.extend([
                f"Reference   {reading['reference_id']}  ({reading['vehicle_class']}, {reading['vehicle_type']})",
                f"Speed       {reading['speed_kmh']:.2f} km/h",
                f"Lane        {reading['lane_id']}  (index {reading['lane_index']})",
                f"Position    {reading['lane_position_m']:.2f} m along lane",
                f"Distance    {reading['route_distance_m']:.2f} m traveled",
            ])
            if reading["leader_status"] == "leader found":
                text.extend([f"Leader      {reading['leader_id']} at {reading['leader_speed_kmh']:.2f} km/h",
                             f"Bumper gap  {reading['bumper_gap_m']:.2f} m"])
            else:
                text.append("Leader      no leader")
        self.values.set("\n".join(text))
        self.root.update()

    def close(self):
        if self.root is not None:
            self.root.destroy()
            self.root = None
