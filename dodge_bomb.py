import math
import os
import random
import sys

import pygame as pg

WIDTH, HEIGHT = 1100, 650
SAFE_DIST = 250
MAX_SUB_BOMBS = 4
SPAWN_INTERVAL = 500
DELTA = {
    pg.K_UP: (0, -5),
    pg.K_DOWN: (0, +5),
    pg.K_LEFT: (-5, 0),
    pg.K_RIGHT: (+5, 0),
}
os.chdir(os.path.dirname(os.path.abspath(__file__)))


def check_bound(rct: pg.Rect) -> tuple[bool, bool]:
    """
    オブジェクトが画面内か画面外かを判定し、真理値タプルを返す
    引数 rct: こうかとんRectまたは爆弾Rect
    戻り値: タプル（横方向判定結果, 縦方向判定結果）
            画面内ならTrue、画面外ならFalse
    """
    yoko, tate = True, True
    if rct.left < 0 or WIDTH < rct.right:  # 横方向のはみ出し判定
        yoko = False
    if rct.top < 0 or HEIGHT < rct.bottom:  # 縦方向のはみ出し判定
        tate = False
    return yoko, tate


def create_gameover_surface() -> pg.Surface:
    """
    ゲームオーバー時の暗転背景・文字・泣いているこうかとんのSurfaceを生成する
    戻り値: 描画済みのゲームオーバー用Surface
    """
    bo_img = pg.Surface((WIDTH, HEIGHT))
    pg.draw.rect(bo_img, (0, 0, 0), pg.Rect(0, 0, WIDTH, HEIGHT))
    bo_img.set_alpha(200)  # 半透明に設定

    font_go = pg.font.Font(None, 80)
    txt = font_go.render("Game Over", True, (255, 255, 255))
    txt_rct = txt.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 40))
    bo_img.blit(txt, txt_rct)

    cry_img = pg.image.load("fig/8.png")  # 泣いているこうかとん画像
    cry_rct_left = cry_img.get_rect(
        center=(WIDTH // 2 - 200, HEIGHT // 2 - 40)
    )
    cry_rct_right = cry_img.get_rect(
        center=(WIDTH // 2 + 200, HEIGHT // 2 - 40)
    )
    bo_img.blit(cry_img, cry_rct_left)
    bo_img.blit(cry_img, cry_rct_right)
    return bo_img


def draw_button(
    screen: pg.Surface,
    rct: pg.Rect,
    text: str,
    font: pg.font.Font,
    base_col: tuple[int, int, int],
    hover_col: tuple[int, int, int],
    mouse_pos: tuple[int, int],
) -> None:
    """
    ホバー時の色変化を含めて角丸ボタンを1つ描画する
    引数 screen: 描画先の画面Surface
    引数 rct: ボタンのRect
    引数 text: ボタンに表示する文字列
    引数 font: ボタン文字用Font
    引数 base_col: 通常時のRGB色
    引数 hover_col: カーソルホバー時のRGB色
    引数 mouse_pos: 現在のマウス座標
    """
    color = hover_col if rct.collidepoint(mouse_pos) else base_col
    pg.draw.rect(screen, color, rct, border_radius=12)
    txt_surf = font.render(text, True, (255, 255, 255))
    screen.blit(txt_surf, txt_surf.get_rect(center=rct.center))


def wait_retry_input(
    screen: pg.Surface,
    bg_snapshot: pg.Surface,
    bo_img: pg.Surface,
    retry_rct: pg.Rect,
    quit_rct: pg.Rect,
) -> bool:
    """
    ゲームオーバー画面を描画しながらリトライまたは終了の入力を待機する
    引数 screen: 画面Surface
    引数 bg_snapshot: 衝突瞬間の背景Surface
    引数 bo_img: ゲームオーバー表示用Surface
    引数 retry_rct: RETRYボタンのRect
    引数 quit_rct: QUITボタンのRect
    戻り値: リトライする場合はTrue、終了する場合はFalse
    """
    font_btn = pg.font.Font(None, 45)
    clock = pg.time.Clock()

    while True:
        mouse_pos = pg.mouse.get_pos()
        for event in pg.event.get():
            if event.type == pg.QUIT:
                return False
            if event.type == pg.KEYDOWN and event.key == pg.K_r:
                return True
            if event.type == pg.MOUSEBUTTONDOWN and event.button == 1:
                if retry_rct.collidepoint(mouse_pos):
                    return True
                if quit_rct.collidepoint(mouse_pos):
                    return False

        screen.blit(bg_snapshot, [0, 0])
        screen.blit(bo_img, [0, 0])
        draw_button(
            screen,
            retry_rct,
            "RETRY (R)",
            font_btn,
            (40, 160, 85),
            (60, 200, 110),
            mouse_pos,
        )
        draw_button(
            screen,
            quit_rct,
            "QUIT",
            font_btn,
            (100, 100, 100),
            (150, 150, 150),
            mouse_pos,
        )
        pg.display.update()
        clock.tick(30)


def gameover(screen: pg.Surface) -> bool:
    """
    ゲームオーバー画面とリトライ/終了ボタンを表示し、選択結果を返す
    引数 screen: 画面Surface
    戻り値: リトライする場合はTrue、終了する場合はFalse
    """
    bg_snapshot = screen.copy()  # 衝突瞬間の画面を保持
    bo_img = create_gameover_surface()

    retry_rct = pg.Rect(0, 0, 220, 60)
    retry_rct.center = (WIDTH // 2 - 130, HEIGHT // 2 + 80)
    quit_rct = pg.Rect(0, 0, 220, 60)
    quit_rct.center = (WIDTH // 2 + 130, HEIGHT // 2 + 80)

    return wait_retry_input(
        screen, bg_snapshot, bo_img, retry_rct, quit_rct
    )


def init_bb_imgs() -> tuple[list[pg.Surface], list[int]]:
    """
    サイズの異なる爆弾Surfaceのリストと加速度のリストを生成して返す
    戻り値: タプル（爆弾Surfaceリスト, 加速度リスト）
    """
    bb_imgs = []
    for r in range(1, 11):
        bb_img = pg.Surface((20 * r, 20 * r))
        pg.draw.circle(bb_img, (255, 0, 0), (10 * r, 10 * r), 10 * r)
        bb_img.set_colorkey((0, 0, 0))  # 黒色を透過
        bb_imgs.append(bb_img)
    bb_accs = [a for a in range(1, 11)]
    return bb_imgs, bb_accs


def get_kk_imgs() -> dict[tuple[int, int], pg.Surface]:
    """
    移動量タプルと対応する向きに回転させたこうかとん画像の辞書を返す
    戻り値: キーが移動量タプル、値がこうかとんSurfaceの辞書
    """
    kk_img0 = pg.transform.rotozoom(pg.image.load("fig/3.png"), 0, 0.9)
    kk_img1 = pg.transform.flip(kk_img0, True, False)  # 右向きベース画像
    return {
        (0, 0): kk_img0,
        (-5, 0): kk_img0,
        (-5, -5): pg.transform.rotozoom(kk_img0, -45, 1.0),
        (-5, +5): pg.transform.rotozoom(kk_img0, 45, 1.0),
        (+5, 0): kk_img1,
        (+5, -5): pg.transform.rotozoom(kk_img1, 45, 1.0),
        (+5, +5): pg.transform.rotozoom(kk_img1, -45, 1.0),
        (0, -5): pg.transform.rotozoom(kk_img1, 90, 1.0),
        (0, +5): pg.transform.rotozoom(kk_img1, -90, 1.0),
    }


def calc_orientation(
    org: pg.Rect,
    dst: pg.Rect,
    current_xy: tuple[float, float],
) -> tuple[float, float]:
    """
    orgから見てdstがある方向の正規化済み速度ベクトルを返す
    距離が300未満の場合は慣性としてcurrent_xyを返す
    引数 org: 爆弾のRect
    引数 dst: こうかとんのRect
    引数 current_xy: 現在の速度ベクトル(vx, vy)
    戻り値: 次のフレームの速度ベクトル(vx, vy)
    """
    diff_x = dst.centerx - org.centerx
    diff_y = dst.centery - org.centery
    norm = math.sqrt(diff_x ** 2 + diff_y ** 2)
    if norm < 300:
        return current_xy
    scale = math.sqrt(50) / norm  # ノルムが√50になるように正規化
    return diff_x * scale, diff_y * scale


def create_sub_bomb(
    kk_rct: pg.Rect,
) -> tuple[pg.Surface, pg.Rect, int, int]:
    """
    壁で跳ね返る追加の青い爆弾を、こうかとんから離れた位置に生成する
    引数 kk_rct: こうかとんのRect（出現位置の距離判定用）
    戻り値: タプル（爆弾Surface, 爆弾Rect, x方向速度, y方向速度）
    """
    sub_img = pg.Surface((30, 30))
    pg.draw.circle(sub_img, (0, 100, 255), (15, 15), 15)  # 青い爆弾を描画
    sub_img.set_colorkey((0, 0, 0))
    sub_rct = sub_img.get_rect()
    while True:  # こうかとんから一定距離以上離れるまで座標を再抽選
        sub_rct.centerx = random.randint(30, WIDTH - 30)
        sub_rct.centery = random.randint(30, HEIGHT - 30)
        dist = math.hypot(
            sub_rct.centerx - kk_rct.centerx,
            sub_rct.centery - kk_rct.centery,
        )
        if dist >= SAFE_DIST:
            break
    svx = random.choice([-6, 6])
    svy = random.choice([-6, 6])
    return sub_img, sub_rct, svx, svy


def update_sub_bombs(
    screen: pg.Surface,
    sub_bombs: list[tuple[pg.Surface, pg.Rect, int, int]],
) -> None:
    """
    追加爆弾の移動・壁反射・画面描画を行う
    引数 screen: 画面Surface
    引数 sub_bombs: 追加爆弾タプルのリスト
    """
    for i, (s_img, s_rct, svx, svy) in enumerate(sub_bombs):
        s_rct.move_ip(svx, svy)
        syoko, state = check_bound(s_rct)
        if not syoko:
            svx *= -1
        if not state:
            svy *= -1
        sub_bombs[i] = (s_img, s_rct, svx, svy)
        screen.blit(s_img, s_rct)


def main() -> None:
    """
    「逃げろ！こうかとん」のメインゲームループを実行する
    """
    pg.display.set_caption("逃げろ！こうかとん")
    screen = pg.display.set_mode((WIDTH, HEIGHT))
    bg_img = pg.image.load("fig/pg_bg.jpg")
    kk_imgs = get_kk_imgs()
    bb_imgs, bb_accs = init_bb_imgs()
    clock = pg.time.Clock()

    while True:  # リトライ用の外側ループ
        kk_img = kk_imgs[(0, 0)]
        kk_rct = kk_img.get_rect()
        kk_rct.center = 300, 200
        bb_rct = bb_imgs[0].get_rect()
        bb_rct.centerx = random.randint(0, WIDTH)
        bb_rct.centery = random.randint(0, HEIGHT)
        vx, vy = +5, +5  # 爆弾の基本移動速度
        sub_bombs: list[tuple[pg.Surface, pg.Rect, int, int]] = []
        tmr = 0

        while True:
            for event in pg.event.get():
                if event.type == pg.QUIT:
                    return
            if kk_rct.colliderect(bb_rct) or any(
                kk_rct.colliderect(b[1]) for b in sub_bombs
            ):  # こうかとんと全爆弾の衝突判定
                if gameover(screen):
                    break
                return
            screen.blit(bg_img, [0, 0])

            key_lst = pg.key.get_pressed()
            sum_mv = [0, 0]
            for key, mv in DELTA.items():
                if key_lst[key]:
                    sum_mv[0] += mv[0]
                    sum_mv[1] += mv[1]
            kk_rct.move_ip(sum_mv)
            if check_bound(kk_rct) != (True, True):
                kk_rct.move_ip(-sum_mv[0], -sum_mv[1])
            kk_img = kk_imgs[tuple(sum_mv)]
            screen.blit(kk_img, kk_rct)

            vx, vy = calc_orientation(bb_rct, kk_rct, (vx, vy))
            idx = min(tmr // 500, 9)  # 時間経過に応じた段階インデックス
            avx = vx * bb_accs[idx]
            avy = vy * bb_accs[idx]
            bb_img = bb_imgs[idx]
            bb_rct.width = bb_img.get_rect().width
            bb_rct.height = bb_img.get_rect().height
            bb_rct.move_ip(avx, avy)
            yoko, tate = check_bound(bb_rct)
            if not yoko:
                vx *= -1
            if not tate:
                vy *= -1
            screen.blit(bb_img, bb_rct)

            if (
                tmr > 0
                and tmr % SPAWN_INTERVAL == 0
                and len(sub_bombs) < MAX_SUB_BOMBS
            ):
                sub_bombs.append(create_sub_bomb(kk_rct))
            update_sub_bombs(screen, sub_bombs)

            pg.display.update()
            tmr += 1
            clock.tick(50)


if __name__ == "__main__":
    pg.init()
    main()
    pg.quit()
    sys.exit()