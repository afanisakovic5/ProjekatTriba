import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import json
import math
import random
from utility import cross,points_on_segment,point_in_triangle_strict
from board_of_game import TribaGame


# ============================================================
# RAČUNARSKI IGRAČ (AI)
# ============================================================

class TribaAI:
    def __init__(self, game: TribaGame):
        self.game = game

    def choose_move(self):
        g = self.game
        avail = g.get_available_points()
        n_av = len(avail)
        if n_av < 3:
            return None

        segs = g.get_all_segments()

        # 1. Strategija centralne simetrije:
        # Ako je protivnik odigrao potez i tabla je prije toga bila simetrična,
        # pokušaj odigrati centralno simetričan trougao.
        if g.triangles:
            last_pts = g.triangles[-1]['pts']
            mirrored = tuple(g.mirror_point(p) for p in last_pts)
            # Provjeri da li je ostatak table (prije zadnjeg poteza) simetričan
            if g.is_valid_triangle(*mirrored, existing_segs=segs):
                last_added = g.triangles[-1]['blocked_added']
                if self._mirror_set_matches(g.removed) and self._mirror_set_matches(g.blocked - last_added):
                    return mirrored

        # 2. Egzaktni završni rješavač (kada ostane malo slobodnih tačaka)
        if n_av <= 10:
            winning_move = self._exact_endgame_solve(avail, segs, depth=6)
            if winning_move is not None:
                return winning_move

        # 3. Heurističko ocjenjivanje uzorkovanih validnih trouglova
        candidates = self._sample_valid_moves(avail, segs, max_candidates=160)
        if not candidates:
            return g.find_first_valid_move()

        best_move = None
        best_score = -1e18

        for move in candidates:
            score = self._evaluate_move(move, avail, segs)
            if score > best_score:
                best_score = score
                best_move = move

        return best_move

    def _mirror_set_matches(self, s):
        m, n = self.game.m, self.game.n
        for (x, y) in s:
            if (m - 1 - x, n - 1 - y) not in s:
                return False
        return True

    def _sample_valid_moves(self, avail, segs, max_candidates=160):
        n_av = len(avail)
        moves = []
        seen = set()

        if n_av <= 14:
            for i in range(n_av):
                for j in range(i + 1, n_av):
                    if not self.game._segment_clear(avail[i], avail[j], segs):
                        continue
                    for k in range(j + 1, n_av):
                        a, b, c = avail[i], avail[j], avail[k]
                        if cross(a, b, c) == 0:
                            continue
                        if (self.game._segment_clear(b, c, segs) and
                                self.game._segment_clear(c, a, segs)):
                            moves.append((a, b, c))
            return moves

        attempts = 0
        max_attempts = max_candidates * 15
        while len(moves) < max_candidates and attempts < max_attempts:
            attempts += 1
            a, b, c = random.sample(avail, 3)
            if cross(a, b, c) == 0:
                continue
            key = tuple(sorted((a, b, c)))
            if key in seen:
                continue
            seen.add(key)
            if (self.game._segment_clear(a, b, segs) and
                    self.game._segment_clear(b, c, segs) and
                    self.game._segment_clear(c, a, segs)):
                moves.append((a, b, c))
        return moves

    def _evaluate_move(self, move, avail, segs):
        a, b, c = move
        area2 = abs(cross(a, b, c))

        # Tačke koje se blokiraju stranicama ovog trougla
        seg_pts = set()
        for p, q in ((a, b), (b, c), (c, a)):
            for pt in points_on_segment(p, q):
                if pt not in self.game.removed and pt not in self.game.blocked:
                    seg_pts.add(pt)

        # Koliko tačaka ostaje strogo unutar trougla
        inside = 0
        for pt in avail:
            if pt not in seg_pts and point_in_triangle_strict(pt, a, b, c):
                inside += 1

        # Preferiraj male trouglove koji blokiraju što više protivničkih linija,
        # izoluju 1 ili 2 neiskoristive tačke unutar sebe i čuvaju paritet
        score = 0.0
        score -= area2 * 0.15
        score += len(seg_pts) * 4.0

        if inside in (1, 2):
            score += 6.0  # mrtve tačke unutar trougla
        elif inside >= 3:
            score -= inside * 0.8

        # Bonus za poteze koji blokiraju centar ili blizu centra
        cx = (self.game.m - 1) / 2.0
        cy = (self.game.n - 1) / 2.0
        mx = (a[0] + b[0] + c[0]) / 3.0
        my = (a[1] + b[1] + c[1]) / 3.0
        dist_center = abs(mx - cx) + abs(my - cy)
        score -= dist_center * 0.3

        return score

    def _exact_endgame_solve(self, avail, segs, depth):
        moves = self._sample_valid_moves(avail, segs, max_candidates=60)
        if not moves:
            return None
        for move in moves:
            a, b, c = move
            new_segs = segs + [(a, b), (b, c), (c, a)]
            removed_pts = set()
            for p, q in ((a, b), (b, c), (c, a)):
                for pt in points_on_segment(p, q):
                    removed_pts.add(pt)
            next_avail = [pt for pt in avail if pt not in removed_pts]
            if not self._can_win(next_avail, new_segs, depth - 1):
                return move
        return moves[0]

    def _can_win(self, avail, segs, depth):
        if len(avail) < 3 or depth <= 0:
            return False
        n_av = len(avail)
        for i in range(n_av):
            a = avail[i]
            for j in range(i + 1, n_av):
                b = avail[j]
                if not self.game._segment_clear(a, b, segs):
                    continue
                for k in range(j + 1, n_av):
                    c = avail[k]
                    if cross(a, b, c) == 0:
                        continue
                    if not (self.game._segment_clear(b, c, segs) and
                            self.game._segment_clear(c, a, segs)):
                        continue
                    new_segs = segs + [(a, b), (b, c), (c, a)]
                    removed_pts = set()
                    for p, q in ((a, b), (b, c), (c, a)):
                        for pt in points_on_segment(p, q):
                            removed_pts.add(pt)
                    next_avail = [pt for pt in avail if pt not in removed_pts]
                    if not self._can_win(next_avail, new_segs, depth - 1):
                        return True
        return False


# ============================================================
# TKINTER GUI APLIKACIJA
# ============================================================

class TribaApp:
    CANVAS_SIZE = 680
    PAD = 42

    PRESETS = [
        "Obična pravougaona",
        "Centralni otvor",
        "Romb (Dijamant)",
        "Krst (Plus)",
        "Prsten (Okvir)",
        "Šesterougao",
        "Trouglasta ploča",
        "Šahovnica",
        "Nasumične rupe (20%)",
    ]

    MODES = [
        "Čovjek (1.) vs AI (2.)",
        "AI (1.) vs Čovjek (2.)",
        "Čovjek vs Čovjek",
        "AI vs AI Demo",
    ]

    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Triba — Strateška igra (Tkinter)")
        self.root.configure(bg="#f4f6f9")

        self.game = TribaGame(20, 20)
        self.ai = TribaAI(self.game)
        self.selected = []
        self.hint_triangle = None
        self.edit_mode = False
        self.game_over = False
        self.hover_pt = None
        self.ai_job = None

        self._build_ui()
        self.redraw()

    def _build_ui(self):
        main_frame = tk.Frame(self.root, bg="#f4f6f9")
        main_frame.pack(fill=tk.BOTH, expand=True, padx=12, pady=12)

        # Lijeva strana: Canvas
        canvas_frame = tk.Frame(main_frame, bg="#ffffff", bd=1, relief=tk.SOLID)
        canvas_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.canvas = tk.Canvas(
            canvas_frame,
            width=self.CANVAS_SIZE,
            height=self.CANVAS_SIZE,
            bg="#ffffff",
            highlightthickness=0,
        )
        self.canvas.pack(padx=6, pady=6)
        self.canvas.bind("<Button-1>", self.on_canvas_click)
        self.canvas.bind("<Button-3>", self.on_right_click)
        self.canvas.bind("<Motion>", self.on_mouse_move)
        self.canvas.bind("<Leave>", lambda e: self._clear_hover())

        # Desna strana: Kontrole
        panel = tk.Frame(main_frame, bg="#f4f6f9", width=270)
        panel.pack(side=tk.RIGHT, fill=tk.Y, padx=(14, 0))
        panel.pack_propagate(False)

        tk.Label(
            panel, text="TRIBA", font=("Helvetica", 20, "bold"),
            bg="#f4f6f9", fg="#1f2937"
        ).pack(anchor="w")

        self.status_var = tk.StringVar(value="Na potezu: Igrač 1 (Plavi)")
        tk.Label(
            panel, textvariable=self.status_var, font=("Helvetica", 11, "bold"),
            bg="#f4f6f9", fg="#2563eb", wraplength=255, justify="left"
        ).pack(anchor="w", pady=(6, 4))

        self.info_var = tk.StringVar(value="Slobodnih tačaka: 400 | Trouglova: 0")
        tk.Label(
            panel, textvariable=self.info_var, font=("Helvetica", 9),
            bg="#f4f6f9", fg="#4b5563"
        ).pack(anchor="w", pady=(0, 10))

        # Dimenzije m x n
        dim_frame = tk.LabelFrame(panel, text="Dimenzije ploče (3–20)", bg="#f4f6f9", padx=8, pady=6)
        dim_frame.pack(fill=tk.X, pady=4)

        tk.Label(dim_frame, text="m (kolone):", bg="#f4f6f9").grid(row=0, column=0, sticky="w")
        self.m_var = tk.IntVar(value=20)
        ttk.Spinbox(dim_frame, from_=3, to=20, textvariable=self.m_var, width=5).grid(row=0, column=1, padx=4)

        tk.Label(dim_frame, text="n (redovi):", bg="#f4f6f9").grid(row=0, column=2, sticky="w", padx=(8, 0))
        self.n_var = tk.IntVar(value=20)
        ttk.Spinbox(dim_frame, from_=3, to=20, textvariable=self.n_var, width=5).grid(row=0, column=3, padx=4)

        # Oblik ploče
        tk.Label(panel, text="Oblik ploče:", bg="#f4f6f9", font=("Helvetica", 9, "bold")).pack(anchor="w", pady=(8, 2))
        self.preset_var = tk.StringVar(value=self.PRESETS[0])
        preset_cb = ttk.Combobox(panel, textvariable=self.preset_var, values=self.PRESETS, state="readonly")
        preset_cb.pack(fill=tk.X)

        # Režim igre
        tk.Label(panel, text="Režim igre:", bg="#f4f6f9", font=("Helvetica", 9, "bold")).pack(anchor="w", pady=(8, 2))
        self.mode_var = tk.StringVar(value=self.MODES[0])
        mode_cb = ttk.Combobox(panel, textvariable=self.mode_var, values=self.MODES, state="readonly")
        mode_cb.pack(fill=tk.X)

        # Dugmad za igru
        ttk.Button(panel, text="Nova igra / Primijeni ploču", command=self.new_game).pack(fill=tk.X, pady=(12, 4))

        self.edit_btn_var = tk.StringVar(value="Uredi ploču (Izbaci tačke): OFF")
        ttk.Button(panel, textvariable=self.edit_btn_var, command=self.toggle_edit_mode).pack(fill=tk.X, pady=3)

        ttk.Button(panel, text="Pomoć (Prikaži potez)", command=self.show_hint).pack(fill=tk.X, pady=3)
        ttk.Button(panel, text="Vrati potez (Undo)", command=self.undo).pack(fill=tk.X, pady=3)

        # JSON uvoz/izvoz
        json_frame = tk.Frame(panel, bg="#f4f6f9")
        json_frame.pack(fill=tk.X, pady=(8, 4))
        ttk.Button(json_frame, text="Sačuvaj JSON", command=self.export_json).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(0, 3))
        ttk.Button(json_frame, text="Učitaj JSON", command=self.import_json).pack(side=tk.RIGHT, expand=True, fill=tk.X, padx=(3, 0))

        # Koordinate pod kursorom
        self.coord_var = tk.StringVar(value="Tačka: -")
        tk.Label(
            panel, textvariable=self.coord_var, font=("Helvetica", 10, "bold"),
            bg="#f4f6f9", fg="#374151"
        ).pack(anchor="w", pady=(10, 4))

        # Legenda
        legend = (
            "Legenda:\n"
            "• Plavi / Crveni: trouglovi igrača\n"
            "• × : blokirana tačka (stranica prešla)\n"
            "• Isprekidani krug: izbačena tačka\n"
            "  (ne može biti vrh, stranica smije preko nje)\n"
            "• Desni klik: poništi odabir"
        )
        tk.Label(
            panel, text=legend, font=("Helvetica", 8),
            bg="#e5e7eb", fg="#1f2937", justify="left", padx=8, pady=6
        ).pack(fill=tk.X, side=tk.BOTTOM)

    # ---------- KOORDINATE ----------

    def _grid_step(self):
        usable = self.CANVAS_SIZE - 2 * self.PAD
        mx = max(1, self.game.m - 1)
        my = max(1, self.game.n - 1)
        return min(usable / mx, usable / my)

    def _origin(self):
        step = self._grid_step()
        w = (self.game.m - 1) * step
        h = (self.game.n - 1) * step
        return (self.CANVAS_SIZE - w) / 2, (self.CANVAS_SIZE - h) / 2

    def grid_to_px(self, x, y):
        ox, oy = self._origin()
        step = self._grid_step()
        return ox + x * step, oy + y * step

    def px_to_grid(self, px, py):
        ox, oy = self._origin()
        step = self._grid_step()
        gx = round((px - ox) / step)
        gy = round((py - oy) / step)
        if 0 <= gx < self.game.m and 0 <= gy < self.game.n:
            cx, cy = self.grid_to_px(gx, gy)
            if math.hypot(px - cx, py - cy) <= max(10, step * 0.45):
                return (gx, gy)
        return None

    def _pt_label(self, pt):
        x, y = pt
        return f"{chr(65 + x)}{y + 1}"

    # ---------- AKCIJE ----------

    def _cancel_ai_job(self):
        if self.ai_job is not None:
            self.root.after_cancel(self.ai_job)
            self.ai_job = None

    def new_game(self):
        self._cancel_ai_job()
        m = max(3, min(20, int(self.m_var.get())))
        n = max(3, min(20, int(self.n_var.get())))
        self.m_var.set(m)
        self.n_var.set(n)
        self.game.set_board(m, n)
        self.game.apply_preset(self.preset_var.get())
        self.selected.clear()
        self.hint_triangle = None
        self.game_over = False
        self.edit_mode = False
        self.edit_btn_var.set("Uredi ploču (Izbaci tačke): OFF")
        self._update_status()
        self.redraw()
        self._maybe_trigger_ai()

    def toggle_edit_mode(self):
        self._cancel_ai_job()
        self.edit_mode = not self.edit_mode
        self.selected.clear()
        self.hint_triangle = None
        self.edit_btn_var.set(
            "Uredi ploču (Izbaci tačke): ON" if self.edit_mode else "Uredi ploču (Izbaci tačke): OFF"
        )
        if self.edit_mode:
            self.status_var.set("Uređivač: kliknite na tačke za izbacivanje/vraćanje.")
        else:
            self._update_status()
            self._maybe_trigger_ai()
        self.redraw()

    def show_hint(self):
        if self.game_over or self.edit_mode:
            return
        move = self.ai.choose_move()
        if move:
            self.hint_triangle = move
            self.status_var.set(
                f"Pomoć: {self._pt_label(move[0])}, {self._pt_label(move[1])}, {self._pt_label(move[2])}"
            )
        else:
            self.hint_triangle = None
            self.status_var.set("Nema dozvoljenih poteza!")
        self.redraw()

    def undo(self):
        self._cancel_ai_job()
        self.selected.clear()
        self.hint_triangle = None
        self.game_over = False
        if self.game.undo_move():
            # Ako je protiv AI, vrati još jedan potez ako je AI na redu
            mode = self.mode_var.get()
            if ("vs AI" in mode or "AI (1.)" in mode) and self._is_ai_turn():
                self.game.undo_move()
        self._update_status()
        self.redraw()

    def export_json(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON fajl", "*.json")]
        )
        if not path:
            return
        data = {
            "m": self.game.m,
            "n": self.game.n,
            "removed": sorted(list(self.game.removed)),
        }
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        messagebox.showinfo("Sačuvano", "Ploča je uspješno sačuvana u JSON.")

    def import_json(self):
        path = filedialog.askopenfilename(filetypes=[("JSON fajl", "*.json")])
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            m = max(3, min(20, int(data["m"])))
            n = max(3, min(20, int(data["n"])))
            removed = [(int(p[0]), int(p[1])) for p in data.get("removed", [])]
            self.m_var.set(m)
            self.n_var.set(n)
            self.game.set_board(m, n, removed)
            self.selected.clear()
            self.hint_triangle = None
            self.game_over = False
            self._update_status()
            self.redraw()
            self._maybe_trigger_ai()
        except Exception as e:
            messagebox.showerror("Greška", f"Neispravan JSON fajl:\n{e}")

    # ---------- MIŠ ----------

    def on_mouse_move(self, event):
        pt = self.px_to_grid(event.x, event.y)
        if pt != self.hover_pt:
            self.hover_pt = pt
            self.coord_var.set(f"Tačka: {self._pt_label(pt)}" if pt else "Tačka: -")
            self.redraw()

    def _clear_hover(self):
        self.hover_pt = None
        self.coord_var.set("Tačka: -")
        self.redraw()

    def on_right_click(self, event):
        if self.selected:
            self.selected.clear()
            self.redraw()

    def on_canvas_click(self, event):
        pt = self.px_to_grid(event.x, event.y)
        if pt is None:
            return

        if self.edit_mode:
            if pt in self.game.removed:
                self.game.removed.remove(pt)
            elif pt not in self.game.blocked:
                self.game.removed.add(pt)
            self._update_status()
            self.redraw()
            return

        if self.game_over or self._is_ai_turn():
            return

        if pt in self.selected:
            self.selected.remove(pt)
            self.redraw()
            return

        if pt in self.game.removed or pt in self.game.blocked:
            return

        self.selected.append(pt)
        self.hint_triangle = None

        if len(self.selected) == 3:
            a, b, c = self.selected
            if self.game.make_move(a, b, c):
                self.selected.clear()
                self._check_game_over()
                self._update_status()
                self.redraw()
                self._maybe_trigger_ai()
            else:
                messagebox.showwarning(
                    "Nedozvoljen potez",
                    "Trougao je kolinearan ili se siječe/dodiruje sa postojećim trouglom!"
                )
                self.selected.pop()
                self.redraw()
        else:
            self.redraw()

    # ---------- AI LOGIKA ----------

    def _is_ai_turn(self):
        mode = self.mode_var.get()
        p = self.game.current_player
        if mode == "Čovjek (1.) vs AI (2.)":
            return p == 2
        if mode == "AI (1.) vs Čovjek (2.)":
            return p == 1
        if mode == "AI vs AI Demo":
            return True
        return False

    def _maybe_trigger_ai(self):
        if self.game_over or self.edit_mode:
            return
        if self._is_ai_turn():
            self._cancel_ai_job()
            self.ai_job = self.root.after(220, self._do_ai_move)

    def _do_ai_move(self):
        self.ai_job = None
        if self.game_over or self.edit_mode or not self._is_ai_turn():
            return
        move = self.ai.choose_move()
        if move is None:
            self.game_over = True
        else:
            self.game.make_move(*move)
            self._check_game_over()
        self._update_status()
        self.redraw()
        self._maybe_trigger_ai()

    def _check_game_over(self):
        if self.game.find_first_valid_move() is None:
            self.game_over = True

    def _update_status(self):
        avail = len(self.game.get_available_points())
        self.info_var.set(f"Slobodnih tačaka: {avail} | Trouglova: {len(self.game.triangles)}")
        if self.game_over:
            winner = 2 if self.game.current_player == 1 else 1
            color_name = "Plavi" if winner == 1 else "Crveni"
            self.status_var.set(f"Kraj igre! Pobjednik: Igrač {winner} ({color_name})")
        else:
            p = self.game.current_player
            color_name = "Plavi" if p == 1 else "Crveni"
            self.status_var.set(f"Na potezu: Igrač {p} ({color_name})")

    # ---------- CRTANJE ----------

    def redraw(self):
        c = self.canvas
        c.delete("all")
        step = self._grid_step()
        r = max(3, min(7, step * 0.19))

        # Oznake kolona i redova
        for x in range(self.game.m):
            px, py = self.grid_to_px(x, 0)
            c.create_text(px, py - max(14, step * 0.65), text=chr(65 + x),
                          fill="#6b7280", font=("Helvetica", 8))
        for y in range(self.game.n):
            px, py = self.grid_to_px(0, y)
            c.create_text(px - max(16, step * 0.72), py, text=str(y + 1),
                          fill="#6b7280", font=("Helvetica", 8))

        # Nacrtani trouglovi
        for t in self.game.triangles:
            a, b, c_pt = t['pts']
            p1 = self.grid_to_px(*a)
            p2 = self.grid_to_px(*b)
            p3 = self.grid_to_px(*c_pt)
            if t['player'] == 1:
                outline = "#2563eb"
                fill = "#dbeafe"
            else:
                outline = "#dc2626"
                fill = "#fee2e2"
            c.create_polygon(
                p1[0], p1[1], p2[0], p2[1], p3[0], p3[1],
                outline=outline, fill=fill, width=2.2
            )

        # Pomoćni trougao (Hint)
        if self.hint_triangle:
            a, b, c_pt = self.hint_triangle
            p1 = self.grid_to_px(*a)
            p2 = self.grid_to_px(*b)
            p3 = self.grid_to_px(*c_pt)
            c.create_polygon(
                p1[0], p1[1], p2[0], p2[1], p3[0], p3[1],
                outline="#16a34a", fill="", width=2.5, dash=(6, 4)
            )

        # Pregled selekcije
        if len(self.selected) == 2:
            p1 = self.grid_to_px(*self.selected[0])
            p2 = self.grid_to_px(*self.selected[1])
            c.create_line(p1[0], p1[1], p2[0], p2[1], fill="#111827", width=2, dash=(4, 3))
            if self.hover_pt and self.hover_pt not in self.selected:
                p3 = self.grid_to_px(*self.hover_pt)
                valid = self.game.is_valid_triangle(self.selected[0], self.selected[1], self.hover_pt)
                col = "#16a34a" if valid else "#dc2626"
                c.create_polygon(
                    p1[0], p1[1], p2[0], p2[1], p3[0], p3[1],
                    outline=col, fill="", width=2, dash=(4, 3)
                )

        # Tačke mreže
        for x in range(self.game.m):
            for y in range(self.game.n):
                pt = (x, y)
                px, py = self.grid_to_px(x, y)
                if pt in self.game.removed:
                    c.create_oval(
                        px - r, py - r, px + r, py + r,
                        outline="#9ca3af", fill="#ffffff", dash=(2, 2), width=1.2
                    )
                elif pt in self.game.blocked:
                    d = r * 0.85
                    c.create_line(px - d, py - d, px + d, py + d, fill="#6b7280", width=1.6)
                    c.create_line(px - d, py + d, px + d, py - d, fill="#6b7280", width=1.6)
                elif pt in self.selected:
                    c.create_oval(
                        px - r - 2, py - r - 2, px + r + 2, py + r + 2,
                        outline="#111827", fill="#f59e0b", width=2
                    )
                else:
                    col = "#111827" if pt != self.hover_pt else "#2563eb"
                    rr = r if pt != self.hover_pt else r + 2
                    c.create_oval(px - rr, py - rr, px + rr, py + rr, fill=col, outline="")


if __name__ == "__main__":
    root = tk.Tk()
    app = TribaApp(root)
    root.mainloop()