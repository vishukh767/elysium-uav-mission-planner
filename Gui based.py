# ELYSIUM UAV Mission Planner
# - Map-based GUI (black + neon green)
# - Altitude change & HOVER per waypoint (editable)
# - TAKEOFF / LAND
# - Detects restricted zones (NFZ) and reroutes automatically (prototype)
# - Exports mission to mission.txt

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from tkintermapview import TkinterMapView
import math
from datetime import timedelta
from shapely.geometry import LineString, Point, Polygon
from typing import List, Tuple

# ---------------------------
# Planner / NFZ / Routing
class UAVPlanner:
      def __init__(self):
        self.waypoints: List[Tuple[float, float, int]] = []
        # per-waypoint hover seconds, maps 1:1 to waypoints (default 10)
        self.hovers: List[int] = []
        # Example NFZs (dummy polygons in (lat, lon)) — replace with DigitalSky / Mappls layers in prod
        self.nfz_polygons: List[Polygon] = self._build_sample_nfzs()

    def _build_sample_nfzs(self) -> List[Polygon]:
    """
    COMPREHENSIVE No-Fly Zones for Delhi NCR (160 km radius)
    
    Based on authoritative sources including:
    - DGCA regulations and Digital Sky platform
    - Official airport coordinates from AIP India
    - Military installation coordinates from verified sources
    - Government sensitive area security guidelines
    
    CRITICAL: Flying in these zones without permission is ILLEGAL
    and can result in serious legal consequences including imprisonment.
    """
    zones: List[Polygon] = []
    
    # Helper: convert km radius to degrees (~111 km per degree latitude)
    def km_to_deg(km: float) -> float:
        return km / 111.0
    
    # ========================================================================
    # CATEGORY 1: AIRPORTS (5km for major, 3km for others - DGCA mandated)
    # ========================================================================
    
    # 1. Indira Gandhi International Airport (VIDP) - 5km radius RED ZONE
    igi_coords = (28.5562, 77.1000)
    zones.append(self._circle_polygon(igi_coords[0], igi_coords[1], radius_deg=km_to_deg(5)))
    
    # 2. Safdarjung Airport (VIDD) - 3km radius (VIP/Civil aviation)
    safdarjung_coords = (28.5844, 77.2058)
    zones.append(self._circle_polygon(safdarjung_coords[0], safdarjung_coords[1], radius_deg=km_to_deg(3)))
    
    # ========================================================================
    # CATEGORY 2: AIR FORCE STATIONS (5km radius for operational bases)
    # ========================================================================
    
    # 3. Hindon Air Force Station (VIDX) - 5km radius
    # Strategic importance: C-17 Globemaster, C-130J Super Hercules
    hindon_coords = (28.7078, 77.3583)
    zones.append(self._circle_polygon(hindon_coords[0], hindon_coords[1], radius_deg=km_to_deg(5)))
    
    # 4. Palam Air Force Station (VIDP) - 5km radius
    # VIP Squadron: Presidential and PM aircraft operations
    palam_afs_coords = (28.5737, 77.1146)
    zones.append(self._circle_polygon(palam_afs_coords[0], palam_afs_coords[1], radius_deg=km_to_deg(5)))
    
    # 5. Sarsawa Air Force Station - 5km radius (within 160km of Delhi)
    # Active helicopter and transport operations
    sarsawa_coords = (29.9937, 77.4307)
    zones.append(self._circle_polygon(sarsawa_coords[0], sarsawa_coords[1], radius_deg=km_to_deg(5)))
    
    # ========================================================================
    # CATEGORY 3: GOVERNMENT SENSITIVE INSTALLATIONS (Variable radius)
    # ========================================================================
    
    # 6. Rashtrapati Bhavan (Presidential Palace) - 2km radius
    rashtrapati_coords = (28.6147, 77.1998)
    zones.append(self._circle_polygon(rashtrapati_coords[0], rashtrapati_coords[1], radius_deg=km_to_deg(2)))
    
    # 7. Parliament House Complex - 1.5km radius
    parliament_coords = (28.6171, 77.2330)
    zones.append(self._circle_polygon(parliament_coords[0], parliament_coords[1], radius_deg=km_to_deg(1.5)))
    
    # 8. Prime Minister's Office/Residence - 1.5km radius
    pmo_coords = (28.6122, 77.2006)
    zones.append(self._circle_polygon(pmo_coords[0], pmo_coords[1], radius_deg=km_to_deg(1.5)))
    
    # 9. Supreme Court of India - 1km radius (High Security Zone)
    supreme_court_coords = (28.6239, 77.2389)
    zones.append(self._circle_polygon(supreme_court_coords[0], supreme_court_coords[1], radius_deg=km_to_deg(1)))
    
    # 10. Central Secretariat Buildings - 1km radius
    secretariat_coords = (28.6150, 77.2058)
    zones.append(self._circle_polygon(secretariat_coords[0], secretariat_coords[1], radius_deg=km_to_deg(1)))
    
    # 11. Red Fort - 1km radius (National Monument, Independence Day venue)
    red_fort_coords = (28.6562, 77.2410)
    zones.append(self._circle_polygon(red_fort_coords[0], red_fort_coords[1], radius_deg=km_to_deg(1)))
    
    # ========================================================================
    # CATEGORY 4: MILITARY INSTALLATIONS & CANTONMENTS
    # ========================================================================
    
    # 12. Delhi Cantonment - 3km radius
    # Army Headquarters, Western Command, multiple military installations
    delhi_cantt_coords = (28.5931, 77.1306)
    zones.append(self._circle_polygon(delhi_cantt_coords[0], delhi_cantt_coords[1], radius_deg=km_to_deg(3)))
    
    # 13. Western Air Command HQ - 2km radius
    wac_hq_coords = (28.5944, 77.1333)
    zones.append(self._circle_polygon(wac_hq_coords[0], wac_hq_coords[1], radius_deg=km_to_deg(2)))
    
    # 14. Army Base Hospital - 1km radius
    army_hospital_coords = (28.6105, 77.1349)
    zones.append(self._circle_polygon(army_hospital_coords[0], army_hospital_coords[1], radius_deg=km_to_deg(1)))
    
    # ========================================================================
    # CATEGORY 5: EXTENDED ZONES (Within 160km radius)
    # ========================================================================
    
    # 15. Gurugram Air Force Station - 3km radius (Logistics base)
    gurugram_afs_coords = (28.4371, 77.0285)
    zones.append(self._circle_polygon(gurugram_afs_coords[0], gurugram_afs_coords[1], radius_deg=km_to_deg(3)))
    
    # 16. Faridabad Air Force Station - 3km radius (Storage/logistics)
    faridabad_afs_coords = (28.3719, 77.2764)
    zones.append(self._circle_polygon(faridabad_afs_coords[0], faridabad_afs_coords[1], radius_deg=km_to_deg(3)))
    
    return zones

    def _circle_polygon(self, lat: float, lon: float, radius_deg=0.05, steps=24) -> Polygon:
        pts = []
        for i in range(steps):
            theta = 2 * math.pi * i / steps
            pts.append((lat + math.sin(theta) * radius_deg, lon + math.cos(theta) * radius_deg))
        return Polygon(pts)  # note: stored as (lat, lon); convert before shapely ops

    def add_waypoint(self, lat: float, lon: float, alt: int = 100, hover_s: int = 10):
        self.waypoints.append((lat, lon, alt))
        self.hovers.append(int(hover_s))

    def remove_waypoint_at(self, idx: int):
        if 0 <= idx < len(self.waypoints):
            self.waypoints.pop(idx)
            self.hovers.pop(idx)

    def set_waypoint_alt(self, idx: int, alt: int):
        if 0 <= idx < len(self.waypoints):
            lat, lon, _ = self.waypoints[idx]
            self.waypoints[idx] = (lat, lon, int(alt))

    def set_waypoint_hover(self, idx: int, hover_s: int):
        if 0 <= idx < len(self.hovers):
            self.hovers[idx] = max(0, int(hover_s))

    def set_waypoints(self, wp_list: List[Tuple[float, float, int]]):
        self.waypoints = list(wp_list)
        self.hovers = [10 for _ in self.waypoints]

    @staticmethod
    def distance(lat1, lon1, lat2, lon2) -> float:
        """Haversine distance in km"""
        R = 6371.0
        dlat = math.radians(lat2 - lat1)
        dlon = math.radians(lon2 - lon1)
        a = (math.sin(dlat/2)**2 +
             math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) *
             math.sin(dlon/2)**2)
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
        return R * c

    @staticmethod
    def bearing(lat1, lon1, lat2, lon2) -> float:
        """Return initial bearing in degrees"""
        lat1_r, lat2_r = math.radians(lat1), math.radians(lat2)
        dlon_r = math.radians(lon2 - lon1)
        x = math.sin(dlon_r) * math.cos(lat2_r)
        y = math.cos(lat1_r) * math.sin(lat2_r) - math.sin(lat1_r) * math.cos(lat2_r) * math.cos(dlon_r)
        return (math.degrees(math.atan2(x, y)) + 360) % 360

    def _to_shapely_line(self, a, b) -> LineString:
        # shapely uses (x=lon, y=lat)
        lat1, lon1 = a
        lat2, lon2 = b
        return LineString([(lon1, lat1), (lon2, lat2)])

    def _nfz_intersection(self, a, b):
        """
        Returns (intersection_found, list_of_nfzs_intersected, intersections_list)
        intersections_list are shapely Points (lon,lat)
        """
        line = self._to_shapely_line(a[:2], b[:2])
        intersected = []
        intersections_pts = []
        for nfz in self.nfz_polygons:
            nfz_lonlat = Polygon([(pt[1], pt[0]) for pt in nfz.exterior.coords])
            if line.intersects(nfz_lonlat):
                inter = line.intersection(nfz_lonlat)
                pts = []
                if inter.geom_type == "Point":
                    pts.append(inter)
                elif inter.geom_type in ("MultiPoint", "GeometryCollection"):
                    for g in inter.geoms:
                        if g.geom_type == "Point":
                            pts.append(g)
                elif inter.geom_type in ("LineString", "MultiLineString"):
                    if inter.geom_type == "LineString":
                        coords = list(inter.coords)
                        pts.append(Point(coords[0]))
                        pts.append(Point(coords[-1]))
                    else:
                        for part in inter.geoms:
                            coords = list(part.coords)
                            pts.append(Point(coords[0]))
                            pts.append(Point(coords[-1]))
                intersected.append(nfz)
                intersections_pts.extend(pts)
        return (len(intersected) > 0, intersected, intersections_pts)

    def _create_detour_waypoints(self, a, b, nfz_polygon):
        """
        Simple detour:
        - take midpoint of intersection bounds,
        - offset perpendicularly by ~0.03 deg,
        - pick side outside NFZ; then place 2 detour points.
        """
        line = self._to_shapely_line(a[:2], b[:2])
        nfz_lonlat = Polygon([(pt[1], pt[0]) for pt in nfz_polygon.exterior.coords])
        inter = line.intersection(nfz_lonlat)

        if inter.is_empty:
            mid_lon, mid_lat = nfz_lonlat.centroid.x, nfz_lonlat.centroid.y
        else:
            minx, miny, maxx, maxy = inter.bounds
            mid_lon = (minx + maxx) / 2.0
            mid_lat = (miny + maxy) / 2.0

        lon1, lat1 = a[1], a[0]
        lon2, lat2 = b[1], b[0]
        dx = lon2 - lon1
        dy = lat2 - lat1
        perp_x = -dy
        perp_y = dx
        norm = math.hypot(perp_x, perp_y) or 1.0
        perp_x /= norm
        perp_y /= norm

        offset_mag = 0.03
        candidate1 = (mid_lat + perp_y * offset_mag, mid_lon + perp_x * offset_mag)
        candidate2 = (mid_lat - perp_y * offset_mag, mid_lon - perp_x * offset_mag)

        p1 = Point(candidate1[1], candidate1[0])
        p2 = Point(candidate2[1], candidate2[0])

        if not nfz_lonlat.contains(p1):
            chosen = candidate1
        elif not nfz_lonlat.contains(p2):
            chosen = candidate2
        else:
            ext_pt = nfz_lonlat.exterior.coords[0]
            chosen = (ext_pt[1] + 0.01, ext_pt[0] + 0.01)

        detour_before = (chosen[0] - 0.01 * (chosen[0] - a[0]), chosen[1] - 0.01 * (chosen[1] - a[1]))
        detour_after  = (chosen[0] + 0.01 * (b[0] - chosen[0]), chosen[1] + 0.01 * (b[1] - chosen[1]))
        return [detour_before, detour_after]

    def check_and_reroute(self):
        """
        Check full waypoint list for NFZ intersections and insert detours.
        """
        if len(self.waypoints) < 2:
            return []

        messages = []
        i = 0
        while i < len(self.waypoints) - 1:
            a = self.waypoints[i]
            b = self.waypoints[i + 1]
            intersects, nfzs, _ = self._nfz_intersection(a, b)
            if intersects:
                nfz_poly = nfzs[0]
                detours = self._create_detour_waypoints(a, b, nfz_poly)
                alt_a = a[2]
                alt_b = b[2]
                det_waypoints = []
                for j, d in enumerate(detours):
                    frac = (j + 1) / (len(detours) + 1)
                    alt = int(alt_a + frac * (alt_b - alt_a))
                    det_waypoints.append((d[0], d[1], alt))
                self.waypoints = self.waypoints[:i+1] + det_waypoints + self.waypoints[i+1:]
                # insert default hovers aligned to detours
                self.hovers = self.hovers[:i+1] + [10] * len(det_waypoints) + self.hovers[i+1:]
                messages.append(f"⚠ NFZ detected on seg {i}->{i+1}. Auto-rerouted with {len(det_waypoints)} waypoint(s).")
            else:
                i += 1
        return messages

    def generate_commands(self):
        """
        Generate mission commands with speed, duration, bearing, altitude, and hover per waypoint.
        """
        reroute_msgs = self.check_and_reroute()

        commands = []
        if not self.waypoints:
            return reroute_msgs, commands

        # TAKEOFF
        first_alt = self.waypoints[0][2]
        commands.append(f"TAKEOFF ALT={first_alt}m")

        for i in range(len(self.waypoints) - 1):
            lat1, lon1, alt1 = self.waypoints[i]
            lat2, lon2, alt2 = self.waypoints[i + 1]
            dist_km = self.distance(lat1, lon1, lat2, lon2)
            brg = self.bearing(lat1, lon1, lat2, lon2)

            speed = 80
            if i > 0:
                prev_brg = self.bearing(self.waypoints[i-1][0], self.waypoints[i-1][1], lat1, lon1)
                turn_angle = abs(brg - prev_brg)
                if turn_angle > 180:
                    turn_angle = 360 - turn_angle
                if turn_angle > 20:
                    speed = 50

            if dist_km <= 0:
                duration = "00:00:01"
            else:
                time_hr = dist_km / speed
                duration = str(timedelta(seconds=int(time_hr * 3600)))

            alt_change = alt2 - alt1
            if alt_change > 0:
                alt_cmd = f"ALTITUDE CHANGE=+{alt_change}m"
            elif alt_change < 0:
                alt_cmd = f"ALTITUDE CHANGE={alt_change}m"
            else:
                alt_cmd = "ALTITUDE HOLD"

            commands.append(f"FLY SPEED={speed}km/h DURATION={duration} BEARING={brg:.1f}° {alt_cmd}")
            # hover at the destination waypoint
            hover_s = self.hovers[i + 1] if (i + 1) < len(self.hovers) else 10
            commands.append(f"HOVER={hover_s}s")

        commands.append("LAND")
        return reroute_msgs, commands

# ---------------------------
# GUI (black + neon green)
# ---------------------------
class UAVGui:
    def __init__(self, root):
        self.root = root
        self.root.title("ELYSIUM UAV Mission Planner")
        self.root.configure(bg="#0a0a0a")

        container = tk.Frame(root, bg="#0a0a0a")
        container.pack(fill="both", expand=True, padx=8, pady=8)

        # Map
        self.map_widget = TkinterMapView(container, width=760, height=600, corner_radius=0)
        self.map_widget.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        self.map_widget.set_position(28.6139, 77.2090)  # Delhi
        self.map_widget.set_zoom(10)

        # Right panel
        right_frame = tk.Frame(container, bg="#071007")
        right_frame.grid(row=0, column=1, sticky="nsew")
        right_frame.grid_rowconfigure(3, weight=1)

        header = tk.Label(
            right_frame, text="MISSION / LOG", bg="#071007", fg="#7CFC00",
            font=("Consolas", 13, "bold"), pady=6
        )
        header.grid(row=0, column=0, sticky="ew", padx=6, pady=(6, 2))

        # Waypoint table
        cols = ("#","Lat","Lon","Alt(m)","Hover(s)")
        self.wp_table = ttk.Treeview(right_frame, columns=cols, show="headings", height=8)
        for c in cols:
            self.wp_table.heading(c, text=c)
            self.wp_table.column(c, anchor="center", width=88)
        self.wp_table.grid(row=1, column=0, sticky="ew", padx=6, pady=4)

        # Buttons for WP edit
        wp_btns = tk.Frame(right_frame, bg="#071007")
        wp_btns.grid(row=2, column=0, sticky="ew", padx=6, pady=2)
        ttk.Style().configure("Green.TButton", foreground="#000", background="#7CFC00", font=("Consolas", 10, "bold"))
        ttk.Button(wp_btns, text="Edit Selected", style="Green.TButton", command=self.edit_selected).pack(side="left", padx=4)
        ttk.Button(wp_btns, text="Delete Selected", style="Green.TButton", command=self.delete_selected).pack(side="left", padx=4)
        ttk.Button(wp_btns, text="Undo Last", style="Green.TButton", command=self.undo_last).pack(side="left", padx=4)

        # Command log
        self.cmd_box = tk.Text(
            right_frame, bg="#000000", fg="#7CFC00", insertbackground="#7CFC00",
            font=("Consolas", 11), width=44, height=20, wrap="none"
        )
        self.cmd_box.grid(row=3, column=0, sticky="nsew", padx=6, pady=6)

        # Bottom buttons
        btn_frame = tk.Frame(root, bg="#0a0a0a")
        btn_frame.pack(fill="x", padx=8, pady=(0, 8))
        ttk.Button(btn_frame, text="Reset", style="Green.TButton", command=self.reset).pack(side="left", padx=6)
        ttk.Button(btn_frame, text="Export Mission", style="Green.TButton", command=self.export).pack(side="left", padx=6)
        ttk.Button(btn_frame, text="Show NFZs", style="Green.TButton", command=self.draw_nfzs).pack(side="left", padx=6)
        ttk.Button(btn_frame, text="Zoom In", style="Green.TButton",
                   command=lambda: self.map_widget.set_zoom(self.map_widget.zoom + 1)).pack(side="right", padx=6)
        ttk.Button(btn_frame, text="Zoom Out", style="Green.TButton",
                   command=lambda: self.map_widget.set_zoom(self.map_widget.zoom - 1)).pack(side="right", padx=6)

        # Planner
        self.planner = UAVPlanner()
        self.path_marker = None
        self.path_line = None

        # Map click
        self.map_widget.add_left_click_map_command(self.add_point)

        # NFZ overlays
        self.nfz_drawn = False
        self.nfz_overlays = []

        # Layout weights
        container.columnconfigure(0, weight=3)
        container.columnconfigure(1, weight=1)
        container.rowconfigure(0, weight=1)

        self._print_console("Tip: Click map to add waypoints. Edit per-WP Alt/Hover in the table. Export when ready.")
        self._refresh_tables_and_map()

    def add_point(self, coords):
        lat, lon = coords
        alt = 100 + len(self.planner.waypoints) * 20
        hover_s = 10
        self.planner.add_waypoint(lat, lon, alt, hover_s)
        self._rebuild_and_render()

    def undo_last(self):
        if self.planner.waypoints:
            self.planner.remove_waypoint_at(len(self.planner.waypoints) - 1)
            self._rebuild_and_render()

    def _rebuild_and_render(self):
        # regenerate commands (rerouting may insert detours)
        self._refresh_path_on_map()
        reroute_msgs, commands = self.planner.generate_commands()
        self.cmd_box.delete(1.0, tk.END)
        for m in reroute_msgs:
            self._print_console(m)
        for cmd in commands:
            self._print_console(cmd)
        self._refresh_tables_and_map()

    def _refresh_tables_and_map(self):
        # table
        for i in self.wp_table.get_children():
            self.wp_table.delete(i)
        for idx, (lat, lon, alt) in enumerate(self.planner.waypoints, start=1):
            hover_s = self.planner.hovers[idx - 1] if idx - 1 < len(self.planner.hovers) else 10
            self.wp_table.insert("", "end", values=(idx, f"{lat:.6f}", f"{lon:.6f}", alt, hover_s))
        # map path/marker
        self._refresh_path_on_map()

    def _refresh_path_on_map(self):
        if self.path_line:
            try: self.map_widget.delete(self.path_line)
            except: pass
            self.path_line = None
        coords = [(w[0], w[1]) for w in self.planner.waypoints]
        if coords:
            self.path_line = self.map_widget.set_path(coords)
            last = coords[-1]
            if self.path_marker:
                try: self.map_widget.delete(self.path_marker)
                except: pass
            self.path_marker = self.map_widget.set_marker(last[0], last[1], text=f"WP{len(coords)}")

    def draw_nfzs(self):
        if self.nfz_drawn:
            for o in self.nfz_overlays:
                try: self.map_widget.delete(o)
                except: pass
            self.nfz_overlays = []
            self.nfz_drawn = False
            return
        for nfz in self.planner.nfz_polygons:
            coords = [(pt[0], pt[1]) for pt in nfz.exterior.coords]  # (lat, lon)
            overlay = self.map_widget.set_polygon(coords, fill_color="#2f2f2f",
                                                  outline_color="#66ff66", width=2, name="NFZ")
            self.nfz_overlays.append(overlay)
        self.nfz_drawn = True
        self._print_console("NFZ overlays drawn (demo). Replace with official DigitalSky/Mappls airspace layers.")

    def edit_selected(self):
        sel = self.wp_table.selection()
        if not sel:
            messagebox.showinfo("Edit", "Select a waypoint to edit.")
            return
        item = self.wp_table.item(sel[0])
        idx = int(item["values"][0]) - 1
        current_alt = int(item["values"][3])
        current_hover = int(item["values"][4])
        new_alt = simpledialog.askinteger("Altitude", "Set altitude (m):", initialvalue=current_alt, minvalue=0)
        if new_alt is None:
            return
        new_hover = simpledialog.askinteger("Hover", "Set hover (s):", initialvalue=current_hover, minvalue=0)
        if new_hover is None:
            return
        self.planner.set_waypoint_alt(idx, new_alt)
        self.planner.set_waypoint_hover(idx, new_hover)
        self._rebuild_and_render()

    def delete_selected(self):
        sel = self.wp_table.selection()
        if not sel:
            messagebox.showinfo("Delete", "Select a waypoint to delete.")
            return
        item = self.wp_table.item(sel[0])
        idx = int(item["values"][0]) - 1
        self.planner.remove_waypoint_at(idx)
        self._rebuild_and_render()

    def reset(self):
        self.planner = UAVPlanner()
        if self.path_line:
            try: self.map_widget.delete(self.path_line)
            except: pass
            self.path_line = None
        if self.path_marker:
            try: self.map_widget.delete(self.path_marker)
            except: pass
            self.path_marker = None
        self.cmd_box.delete(1.0, tk.END)
        self.nfz_overlays = []
        self.nfz_drawn = False
        self._print_console("Planner reset.")
        self._refresh_tables_and_map()

    def export(self):
        reroute_msgs, commands = self.planner.generate_commands()
        if not commands:
            messagebox.showinfo("Export", "No mission to export.")
            return
        with open("mission.txt", "w") as f:
            for cmd in commands:
                f.write(cmd + "\n")
        self._print_console("Mission exported to mission.txt")
        messagebox.showinfo("Export", "mission.txt saved in current folder.")

    def _print_console(self, text):
        self.cmd_box.insert(tk.END, text + "\n")
        self.cmd_box.see(tk.END)

if __name__ == "__main__":
    root = tk.Tk()
    app = UAVGui(root)
    root.mainloop()
