import pygame
import random
import math

# Inisialisasi Pygame
pygame.init()

# Konstanta
WIDTH, HEIGHT = 1200, 800
FPS = 60
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
RED = (255, 0, 0)
GREEN = (0, 255, 0)
BLUE = (100, 150, 255)
YELLOW = (255, 255, 0)
PURPLE = (200, 0, 200)
ORANGE = (255, 100, 0)
DARK_RED = (180, 0, 0)
GRAY = (100, 100, 100)

# Setup display
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Monte Carlo NPC vs Monsters Simulation")
clock = pygame.time.Clock()
font = pygame.font.Font(None, 28)
small_font = pygame.font.Font(None, 20)

class Monster:
    """Monster yang mengejar NPC"""
    def __init__(self, x, y, monster_id):
        self.x = x
        self.y = y
        self.id = monster_id
        self.radius = 20
        self.speed = 1.8
        self.color = RED
        self.target = None
        self.alive = True
        self.detection_radius = 200
        
    def find_nearest_npc(self, npcs):
        """Cari NPC terdekat untuk dikejar"""
        nearest = None
        min_dist = float('inf')
        
        for npc in npcs:
            if npc.alive:
                dist = math.sqrt((self.x - npc.x)**2 + (self.y - npc.y)**2)
                if dist < min_dist and dist < self.detection_radius:
                    min_dist = dist
                    nearest = npc
        
        return nearest
    
    def update(self, npcs):
        if not self.alive:
            return
        
        # Cari target
        target = self.find_nearest_npc(npcs)
        
        if target:
            # Kejar target
            dx = target.x - self.x
            dy = target.y - self.y
            dist = math.sqrt(dx**2 + dy**2)
            
            if dist > 0:
                self.x += (dx / dist) * self.speed
                self.y += (dy / dist) * self.speed
            
            # Cek tabrakan dengan NPC
            if dist < self.radius + target.radius:
                target.alive = False
                print(f"Monster {self.id} caught NPC {target.id}!")
        else:
            # Gerakan random jika tidak ada target
            self.x += random.uniform(-1, 1)
            self.y += random.uniform(-1, 1)
        
        # Batasi di dalam layar
        self.x = max(self.radius, min(WIDTH - self.radius, self.x))
        self.y = max(self.radius, min(HEIGHT - self.radius, self.y))
    
    def draw(self, surface):
        if self.alive:
            # Body monster
            pygame.draw.circle(surface, self.color, (int(self.x), int(self.y)), self.radius)
            pygame.draw.circle(surface, DARK_RED, (int(self.x), int(self.y)), self.radius, 3)
            
            # Mata
            eye_offset = 6
            pygame.draw.circle(surface, YELLOW, (int(self.x - eye_offset), int(self.y - 5)), 4)
            pygame.draw.circle(surface, YELLOW, (int(self.x + eye_offset), int(self.y - 5)), 4)
            pygame.draw.circle(surface, BLACK, (int(self.x - eye_offset), int(self.y - 5)), 2)
            pygame.draw.circle(surface, BLACK, (int(self.x + eye_offset), int(self.y - 5)), 2)
            
            # Detection radius (semi-transparent)
            s = pygame.Surface((self.detection_radius * 2, self.detection_radius * 2), pygame.SRCALPHA)
            pygame.draw.circle(s, (255, 0, 0, 20), (self.detection_radius, self.detection_radius), self.detection_radius)
            surface.blit(s, (int(self.x - self.detection_radius), int(self.y - self.detection_radius)))
            
            # ID
            id_text = small_font.render(f"M{self.id}", True, WHITE)
            surface.blit(id_text, (int(self.x) - 10, int(self.y) + self.radius + 5))

class NPC:
    """NPC yang menghindari monster menggunakan Monte Carlo pathfinding"""
    def __init__(self, x, y, npc_id):
        self.x = x
        self.y = y
        self.id = npc_id
        self.radius = 15
        self.speed = 2.5
        self.color = BLUE
        self.alive = True
        self.fear_radius = 250  # Jarak deteksi monster
        self.path_samples = 30  # Jumlah sample untuk Monte Carlo
        self.panic_mode = False
        
    def monte_carlo_pathfinding(self, monsters, npcs):
        """
        Simulasi Monte Carlo untuk menghindari monster
        Sampling berbagai arah dan pilih yang paling aman
        """
        if not self.alive:
            return (0, 0)
        
        num_samples = self.path_samples
        best_score = -999999
        best_direction = (random.uniform(-1, 1), random.uniform(-1, 1))
        
        # Deteksi monster terdekat
        nearest_monster_dist = float('inf')
        for monster in monsters:
            if monster.alive:
                dist = math.sqrt((self.x - monster.x)**2 + (self.y - monster.y)**2)
                if dist < nearest_monster_dist:
                    nearest_monster_dist = dist
        
        # Aktifkan panic mode jika monster dekat
        self.panic_mode = nearest_monster_dist < self.fear_radius
        
        # Monte Carlo sampling
        for _ in range(num_samples):
            # Generate arah acak
            angle = random.uniform(0, 2 * math.pi)
            dx = math.cos(angle)
            dy = math.sin(angle)
            
            # Simulasi posisi masa depan
            look_ahead_dist = 80 if self.panic_mode else 50
            future_x = self.x + dx * look_ahead_dist
            future_y = self.y + dy * look_ahead_dist
            
            # Hitung score untuk arah ini
            score = 0
            
            # 1. Hindari tepi layar (high penalty)
            margin = 50
            if future_x < margin or future_x > WIDTH - margin:
                score -= 2000
            if future_y < margin or future_y > HEIGHT - margin:
                score -= 2000
            
            # 2. Hindari monster (CRITICAL)
            for monster in monsters:
                if monster.alive:
                    dist = math.sqrt((future_x - monster.x)**2 + (future_y - monster.y)**2)
                    
                    if dist < monster.radius + self.radius + 30:
                        # Sangat dekat dengan monster - penalty besar
                        score -= 5000
                    elif dist < 100:
                        # Dekat dengan monster
                        score -= 2000 / (dist + 1)
                    elif dist < self.fear_radius:
                        # Dalam radius takut - bonus menjauhi
                        score += dist * 2
                    else:
                        # Jauh dari monster - bonus
                        score += 100
            
            # 3. Jaga jarak dari NPC lain (hindari berkerumun)
            for npc in npcs:
                if npc.alive and npc.id != self.id:
                    dist = math.sqrt((future_x - npc.x)**2 + (future_y - npc.y)**2)
                    if dist < 50:
                        score -= 500
                    elif dist < 100:
                        score -= 100
            
            # 4. Bonus ke arah tengah arena (jika aman)
            if not self.panic_mode:
                center_x, center_y = WIDTH // 2, HEIGHT // 2
                dist_to_center = math.sqrt((future_x - center_x)**2 + (future_y - center_y)**2)
                score += 50 - dist_to_center * 0.1
            
            # Update best direction
            if score > best_score:
                best_score = score
                best_direction = (dx, dy)
        
        return best_direction
    
    def update(self, monsters, npcs):
        if not self.alive:
            return
        
        # Dapatkan arah terbaik dari Monte Carlo
        direction = self.monte_carlo_pathfinding(monsters, npcs)
        
        # Speed boost saat panic
        current_speed = self.speed * 1.5 if self.panic_mode else self.speed
        
        # Bergerak ke arah terbaik
        self.x += direction[0] * current_speed
        self.y += direction[1] * current_speed
        
        # Batasi di dalam layar
        self.x = max(self.radius, min(WIDTH - self.radius, self.x))
        self.y = max(self.radius, min(HEIGHT - self.radius, self.y))
    
    def draw(self, surface):
        if self.alive:
            # Warna berubah saat panic
            color = ORANGE if self.panic_mode else self.color
            
            # Body
            pygame.draw.circle(surface, color, (int(self.x), int(self.y)), self.radius)
            pygame.draw.circle(surface, WHITE, (int(self.x), int(self.y)), self.radius, 2)
            
            # Mata (lebih besar saat panic)
            eye_size = 5 if self.panic_mode else 3
            pygame.draw.circle(surface, WHITE, (int(self.x - 5), int(self.y - 3)), eye_size)
            pygame.draw.circle(surface, WHITE, (int(self.x + 5), int(self.y - 3)), eye_size)
            pygame.draw.circle(surface, BLACK, (int(self.x - 5), int(self.y - 3)), 2)
            pygame.draw.circle(surface, BLACK, (int(self.x + 5), int(self.y - 3)), 2)
            
            # ID
            id_text = small_font.render(str(self.id), True, BLACK)
            surface.blit(id_text, (int(self.x) - 5, int(self.y) + self.radius + 5))
            
            # Panic indicator
            if self.panic_mode:
                pygame.draw.circle(surface, YELLOW, (int(self.x), int(self.y - self.radius - 10)), 4)

class MonsterSpawner:
    """Spawner monster dengan waktu acak menggunakan Monte Carlo"""
    def __init__(self):
        self.spawn_timer = 0
        self.base_interval = 60  # Base: 1 detik
        self.spawn_interval = self.calculate_spawn_interval()
        self.monster_count = 0
        self.max_monsters = 15
        
    def calculate_spawn_interval(self):
        """
        Monte Carlo untuk menentukan interval spawn
        Distribusi yang lebih cepat (30-90 frames = 0.5-1.5 detik)
        """
        # Gunakan distribusi beta untuk bias ke spawn cepat
        samples = [random.uniform(30, 90) for _ in range(10)]
        
        # Pilih sample dengan probabilitas lebih tinggi untuk nilai kecil
        weights = [1 / (s + 1) for s in samples]
        total_weight = sum(weights)
        weights = [w / total_weight for w in weights]
        
        # Weighted random choice
        choice = random.choices(samples, weights=weights)[0]
        return int(choice)
    
    def get_spawn_position(self, npcs):
        """
        Monte Carlo untuk posisi spawn yang strategis
        Spawn di dekat NPC tapi tidak terlalu dekat
        """
        num_samples = 20
        best_score = -999999
        best_pos = (WIDTH // 2, HEIGHT // 2)
        
        for _ in range(num_samples):
            # Random posisi di tepi layar
            side = random.choice(['top', 'bottom', 'left', 'right'])
            
            if side == 'top':
                x, y = random.randint(50, WIDTH - 50), random.randint(20, 80)
            elif side == 'bottom':
                x, y = random.randint(50, WIDTH - 50), random.randint(HEIGHT - 80, HEIGHT - 20)
            elif side == 'left':
                x, y = random.randint(20, 80), random.randint(50, HEIGHT - 50)
            else:  # right
                x, y = random.randint(WIDTH - 80, WIDTH - 20), random.randint(50, HEIGHT - 50)
            
            # Score berdasarkan jarak ke NPC terdekat
            score = 0
            min_dist = float('inf')
            
            for npc in npcs:
                if npc.alive:
                    dist = math.sqrt((x - npc.x)**2 + (y - npc.y)**2)
                    if dist < min_dist:
                        min_dist = dist
            
            # Prefer jarak 150-300 dari NPC (tidak terlalu dekat, tidak terlalu jauh)
            if 150 < min_dist < 300:
                score += 1000
            elif min_dist < 150:
                score -= 500  # Terlalu dekat
            else:
                score += 200  # Jauh tapi OK
            
            if score > best_score:
                best_score = score
                best_pos = (x, y)
        
        return best_pos
    
    def update(self, monsters, npcs):
        self.spawn_timer += 1
        
        alive_monsters = sum(1 for m in monsters if m.alive)
        
        if self.spawn_timer >= self.spawn_interval and alive_monsters < self.max_monsters:
            # Spawn monster di posisi strategis
            x, y = self.get_spawn_position(npcs)
            self.monster_count += 1
            monsters.append(Monster(x, y, self.monster_count))
            
            print(f"Monster {self.monster_count} spawned at ({int(x)}, {int(y)}) after {self.spawn_interval} frames")
            
            # Reset timer dan hitung interval baru
            self.spawn_timer = 0
            self.spawn_interval = self.calculate_spawn_interval()

def draw_statistics(surface, npcs, monsters, spawner, frame_count):
    """Gambar UI dan statistik"""
    y_offset = 10
    
    # Judul
    title = font.render("Monte Carlo: NPC Survival Simulation", True, WHITE)
    surface.blit(title, (10, y_offset))
    y_offset += 35
    
    # Statistik NPC
    alive_npcs = sum(1 for npc in npcs if npc.alive)
    npc_text = font.render(f"NPCs Alive: {alive_npcs} / {len(npcs)}", True, GREEN if alive_npcs > 0 else RED)
    surface.blit(npc_text, (10, y_offset))
    y_offset += 30
    
    # Statistik Monster
    alive_monsters = sum(1 for m in monsters if m.alive)
    monster_text = font.render(f"Monsters: {alive_monsters}", True, RED)
    surface.blit(monster_text, (10, y_offset))
    y_offset += 30
    
    # Next spawn
    next_spawn = spawner.spawn_interval - spawner.spawn_timer
    spawn_text = small_font.render(f"Next spawn in: {next_spawn} frames", True, YELLOW)
    surface.blit(spawn_text, (10, y_offset))
    y_offset += 25
    
    # Time
    time_sec = frame_count // FPS
    time_text = small_font.render(f"Time: {time_sec}s", True, WHITE)
    surface.blit(time_text, (10, y_offset))
    y_offset += 30
    
    # Legend
    y_offset += 10
    legend_title = small_font.render("Legend:", True, WHITE)
    surface.blit(legend_title, (10, y_offset))
    y_offset += 20
    
    pygame.draw.circle(surface, BLUE, (25, y_offset + 7), 8)
    legend1 = small_font.render("Blue: NPC (Normal)", True, WHITE)
    surface.blit(legend1, (40, y_offset))
    y_offset += 22
    
    pygame.draw.circle(surface, ORANGE, (25, y_offset + 7), 8)
    legend2 = small_font.render("Orange: NPC (Panic!)", True, WHITE)
    surface.blit(legend2, (40, y_offset))
    y_offset += 22
    
    pygame.draw.circle(surface, RED, (25, y_offset + 7), 8)
    legend3 = small_font.render("Red: Monster", True, WHITE)
    surface.blit(legend3, (40, y_offset))
    y_offset += 30
    
    # Info Monte Carlo
    info_title = small_font.render("Monte Carlo Features:", True, YELLOW)
    surface.blit(info_title, (10, y_offset))
    y_offset += 20
    
    info1 = small_font.render("• NPC pathfinding (30 samples)", True, GRAY)
    info2 = small_font.render("• Fast monster spawn (0.5-1.5s)", True, GRAY)
    info3 = small_font.render("• Strategic spawn positions", True, GRAY)
    
    surface.blit(info1, (10, y_offset))
    surface.blit(info2, (10, y_offset + 18))
    surface.blit(info3, (10, y_offset + 36))
    
    # Game Over
    if alive_npcs == 0:
        game_over = font.render("GAME OVER - All NPCs Caught!", True, RED)
        rect = game_over.get_rect(center=(WIDTH // 2, HEIGHT // 2))
        # Background
        pygame.draw.rect(surface, BLACK, (rect.x - 10, rect.y - 10, rect.width + 20, rect.height + 20))
        pygame.draw.rect(surface, RED, (rect.x - 10, rect.y - 10, rect.width + 20, rect.height + 20), 3)
        surface.blit(game_over, rect)
        
        restart_text = small_font.render("Press R to Restart", True, WHITE)
        restart_rect = restart_text.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 40))
        surface.blit(restart_text, restart_rect)

def initialize_game():
    """Inisialisasi atau reset game"""
    npcs = []
    for i in range(5):
        x = random.randint(200, WIDTH - 200)
        y = random.randint(200, HEIGHT - 200)
        npcs.append(NPC(x, y, i + 1))
    
    monsters = []
    spawner = MonsterSpawner()
    
    return npcs, monsters, spawner

# Inisialisasi game
npcs, monsters, spawner = initialize_game()
frame_count = 0

# Game loop
running = True
while running:
    clock.tick(FPS)
    frame_count += 1
    
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_r:
                # Restart game
                npcs, monsters, spawner = initialize_game()
                frame_count = 0
                print("Game restarted!")
    
    # Update
    spawner.update(monsters, npcs)
    
    for npc in npcs:
        npc.update(monsters, npcs)
    
    for monster in monsters:
        monster.update(npcs)
    
    # Draw
    screen.fill(BLACK)
    
    # Draw grid
    for x in range(0, WIDTH, 100):
        pygame.draw.line(screen, (30, 30, 30), (x, 0), (x, HEIGHT))
    for y in range(0, HEIGHT, 100):
        pygame.draw.line(screen, (30, 30, 30), (0, y), (WIDTH, y))
    
    # Draw entities
    for monster in monsters:
        monster.draw(screen)
    
    for npc in npcs:
        npc.draw(screen)
    
    # Draw UI
    draw_statistics(screen, npcs, monsters, spawner, frame_count)
    
    pygame.display.flip()

pygame.quit()