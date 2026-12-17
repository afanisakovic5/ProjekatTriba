import random
from utility import cross, on_segment,segments_intersect,points_on_segment,point_in_triangle_strict

class TribaGame:
    def __init__(self, m=20, n=20):
        """Najobičnija inicijalizacija matrice"""
        self.m = m  # broj kolona (x: 0..m-1)
        self.n = n  # broj redova   (y: 0..n-1)
        self.removed = set()   # izbačene tačke (ne mogu biti vrh, stranica smije preko njih)
        self.blocked = set()   # zauzete tačke (vrhovi ili tačke preko kojih je prošla stranica)
        self.triangles = []    # lista dictova: {'pts': (a, b, c), 'player': 1/2, 'blocked_added': set()}
        self.current_player = 1

    def reset_state(self):
        """Resetovanje matrice, te liste izbačenih i liste zabranjenih tačaka"""
        self.blocked.clear()
        self.triangles.clear()
        self.current_player = 1

    def set_board(self, m, n, removed=None):
        """Postavljanje dimnezija i liste izbačenih tačaka"""
        self.m = m
        self.n = n
        self.removed = set(removed) if removed else set()
        self.reset_state()

    def apply_preset(self, preset_name):
        """Pravi matrice sa različitim izbačenim poljima, tj. određuje koja su polja
        izbačena"""
        self.removed.clear()
        m, n = self.m, self.n
        cx = (m - 1) / 2.0
        cy = (n - 1) / 2.0

        if preset_name == "Obična pravougaona":
            pass
        elif preset_name == "Centralni otvor":
            rx = max(1, m // 6)
            ry = max(1, n // 6)
            for x in range(m):
                for y in range(n):
                    if abs(x - cx) <= rx and abs(y - cy) <= ry:
                        self.removed.add((x, y))
        elif preset_name == "Romb (Dijamant)":
            rx = max(1.0, m / 2.0 - 0.5)
            ry = max(1.0, n / 2.0 - 0.5)
            for x in range(m):
                for y in range(n):
                    if abs(x - cx) / rx + abs(y - cy) / ry > 1.05:
                        self.removed.add((x, y))
        elif preset_name == "Krst (Plus)":
            arm_x = max(1.0, m * 0.28)
            arm_y = max(1.0, n * 0.28)
            for x in range(m):
                for y in range(n):
                    if abs(x - cx) > arm_x and abs(y - cy) > arm_y:
                        self.removed.add((x, y))
        elif preset_name == "Prsten (Okvir)":
            in_x = max(0.5, m * 0.22)
            in_y = max(0.5, n * 0.22)
            for x in range(m):
                for y in range(n):
                    if abs(x - cx) < in_x and abs(y - cy) < in_y:
                        self.removed.add((x, y))
        elif preset_name == "Šesterougao":
            rx = max(1.0, m / 2.0)
            ry = max(1.0, n / 2.0)
            for x in range(m):
                for y in range(n):
                    nx = abs(x - cx) / rx
                    ny = abs(y - cy) / ry
                    if ny > 0.95 or (nx * 0.85 + ny * 0.55) > 0.98:
                        self.removed.add((x, y))
        elif preset_name == "Trouglasta ploča":
            for x in range(m):
                for y in range(n):
                    if y < (n - 1) - x * ((n - 1) / max(1, m - 1)):
                        self.removed.add((x, y))
        elif preset_name == "Šahovnica":
            for x in range(m):
                for y in range(n):
                    if (x + y) % 2 == 1:
                        self.removed.add((x, y))
        elif preset_name == "Nasumične rupe (20%)":
            pts = [(x, y) for x in range(m) for y in range(n)]
            k = int(len(pts) * 0.2)
            self.removed.update(random.sample(pts, k))

        self.reset_state()#Ako nije ništa od navedenog onda ima sva polja

    def get_available_points(self):
        """Kompaktna funkcija za provjeru svih dostupnih tačaka"""
        return [
            (x, y)
            for x in range(self.m)
            for y in range(self.n)
            if (x, y) not in self.removed and (x, y) not in self.blocked
        ]

    def get_all_segments(self):
        """Vraća listu svih duži od već postojećih trouglova"""
        segs = []
        for t in self.triangles:#pristupa listi svih trouglova, koji su zapisani kao rječnici
            a, b, c = t['pts']#pristupa preko ključa rječniku
            segs.append((a, b))
            segs.append((b, c))
            segs.append((c, a))
        return segs

    def is_valid_triangle(self, a, b, c, existing_segs=None):
        """Provjerava je li trougao legitiman, tj. da nisu tri iste ili kolinearne tačke,
        te da ne presjeca nijedan drugi trougao"""
        if a == b or b == c or a == c:
            return False
        if a in self.removed or b in self.removed or c in self.removed:
            return False
        if a in self.blocked or b in self.blocked or c in self.blocked:
            return False
        if cross(a, b, c) == 0:
            return False

        new_segs = ((a, b), (b, c), (c, a))
        if existing_segs is None:
            existing_segs = self.get_all_segments()

        for s1 in new_segs:
            for s2 in existing_segs:
                if segments_intersect(s1[0], s1[1], s2[0], s2[1]):
                    return False
        return True

    def make_move(self, a, b, c):
        """Provjerava je li poslani trougao legitiman i onda ažurira listu zauzetih tačaka,
        te listu svih trouglova, i mijenja koji je igrač na potezu"""
        if not self.is_valid_triangle(a, b, c):
            return False

        added = set()
        for p, q in ((a, b), (b, c), (c, a)):
            for pt in points_on_segment(p, q):
                if pt not in self.removed and pt not in self.blocked:
                    added.add(pt)

        self.blocked.update(added)#dodaje u blocked listu sve iz liste added
        self.triangles.append({
            'pts': (a, b, c),
            'player': self.current_player,
            'blocked_added': added,
        })
        self.current_player = 2 if self.current_player == 1 else 1
        return True

    def undo_move(self):
        """Poništava prethodni potez, te ažurira izbačene tačke, listu trouglova, listu igrača"""
        if not self.triangles:
            return False
        last = self.triangles.pop()#inicijalizira varijablu na posljednji element liste
        self.blocked.difference_update(last['blocked_added'])#izbacuje posljednji trougao iz liste
        self.current_player = last['player']#mijenja igrača na prethodnog
        return True

    def find_first_valid_move(self):
        available_points = self.get_available_points()
        len_available_points = len(available_points)
        if len_available_points < 3:
            return None
        segs = self.get_all_segments()
        for i in range(len_available_points):
            a = available_points[i]#biramo prvu tačku
            for j in range(i + 1, len_available_points):
                b = available_points[j]
                if not self._segment_clear(a, b, segs):
                    #biramo drugu tačku i provjeravamo da duž te dvije ne presjeca već postojeće duži
                    continue
                for k in range(j + 1, len_available_points):
                    c = available_points[k]
                    if cross(a, b, c) == 0:
                        continue
    #dovoljno je da provjerimo za dvije duži da neće sječi postojeće jer smo već provjerili za jednu
                    if self._segment_clear(b, c, segs) and self._segment_clear(c, a, segs):
                        return (a, b, c)
        return None

    def _segment_clear(self, p, q, segs):
        """Prolazi kroz listu svih postojećih trouglova i provjerava da li neće pq duž presječi
        ijedan od njih, vraća false za hoće presječi i true za neće presječi"""
        for s in segs:
            if segments_intersect(p, q, s[0], s[1]):
                return False
        return True

    def is_board_centrally_symmetric(self):
        """Provjerava da li je ploča sa trenutnom listom izbačenih i zabranjenih tačaka 
        centralno simetrična"""
        m, n = self.m, self.n
        for (x, y) in self.removed:
            if (m - 1 - x, n - 1 - y) not in self.removed:
                return False
        for (x, y) in self.blocked:
            if (m - 1 - x, n - 1 - y) not in self.blocked:
                return False
        return True

    def mirror_point(self, pt):
        """Vraća centralno simetričnu tačku u odnosu na onu koja je proslijeđena kao parametar"""
        return (self.m - 1 - pt[0], self.n - 1 - pt[1])