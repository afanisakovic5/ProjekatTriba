import random
from utility import cross,points_on_segment,point_in_triangle_strict
from board_of_game import TribaGame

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
            if g.is_valid_triangle(*mirrored, existing_segs=segs):#*mirrored je list unpacking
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
        """Prima ako parametar skup i provjerava je li centralno simetričan"""
        m, n = self.game.m, self.game.n
        for (x, y) in s:
            if (m - 1 - x, n - 1 - y) not in s:
                return False
        return True

    def _sample_valid_moves(self, avail, segs, max_candidates=160):
        """Vraća listu dostupnih trouglova, najviše max_candidates
        Za manje od 14 tačaka vraća deterministički, za više vraća stohastički"""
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
        #čak i ako ne nađemo svih max_candidates kandidata želimo završiti petlju ranije
        while len(moves) < max_candidates and attempts < max_attempts:
            attempts += 1
            a, b, c = random.sample(avail, 3)
            if cross(a, b, c) == 0:
                continue
            key = tuple(sorted((a, b, c)))
            if key in seen:
                continue#komunicira sa while petljom, te joj govori da pređe na sljedeću iteraciju
            seen.add(key)
            if (self.game._segment_clear(a, b, segs) and
                    self.game._segment_clear(b, c, segs) and
                    self.game._segment_clear(c, a, segs)):
                moves.append((a, b, c))
        return moves

    def _evaluate_move(self, move, avail, segs):
        """Evaluira potez na osnovi broja tačaka koje su unutar trougla, broja tačaka na dužima i
        udaljenosti od centra"""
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
        """Kad ostane dovoljno malo tačaka, pravi stablo svih mogućih poteza,
        te bira prvi koji mu daje pobjedničku strategiju"""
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
                #vraća potez, ako ne protivnik poslije njega ne može pobijediti
                return move
        return moves[0]

    def _can_win(self, avail, segs, depth):
        """Rekurzivna funkcija koja smanjuje listu dostupnih tačaka i listu svihs segmenata
        dok ne dođe do preniske dubine ili do toga da jedan igrač imam definitivno bolju poziciju"""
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