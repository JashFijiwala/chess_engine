"""
Main driver file.
Handling user input.
Displaying current GameStatus object.
"""
import os
import pygame as p
import ChessEngine, ChessAI
import sys
from multiprocessing import Process, Queue

BOARD_WIDTH = BOARD_HEIGHT = 512
MOVE_LOG_PANEL_WIDTH = 250
MOVE_LOG_PANEL_HEIGHT = BOARD_HEIGHT
DIMENSION = 8
SQUARE_SIZE = BOARD_HEIGHT // DIMENSION
MAX_FPS = 15
IMAGES = {}
MENU_BG_COLOR = (25, 25, 32)
BUTTON_COLOR = (55, 58, 64)
BUTTON_HOVER_COLOR = (80, 85, 95)
BUTTON_SELECTED_COLOR = (120, 90, 60)
TEXT_COLOR = (230, 230, 240)
MIN_AI_DEPTH = 1
MAX_AI_DEPTH = 5
MENU_OPTIONS = (
    {"label": "Human vs Human", "player_one": True, "player_two": True},
    {"label": "Human vs Computer (You play White)", "player_one": True, "player_two": False},
    {"label": "Human vs Computer (You play Black)", "player_one": False, "player_two": True},
    {"label": "Computer vs Computer", "player_one": False, "player_two": False},
)


def _resolve_mode_index(player_one, player_two):
    for index, option in enumerate(MENU_OPTIONS):
        if option["player_one"] == player_one and option["player_two"] == player_two:
            return index
    return 0


def draw_menu_button(screen, rect, text, font, is_active=False, is_hovered=False):
    if is_active:
        color = BUTTON_SELECTED_COLOR
    elif is_hovered:
        color = BUTTON_HOVER_COLOR
    else:
        color = BUTTON_COLOR
    p.draw.rect(screen, color, rect, border_radius=10)
    label_surface = font.render(text, True, TEXT_COLOR)
    label_rect = label_surface.get_rect(center=rect.center)
    screen.blit(label_surface, label_rect)


def run_menu(screen, clock, current_settings=None, allow_resume=False):
    screen_width = BOARD_WIDTH + MOVE_LOG_PANEL_WIDTH
    selected_depth = ChessAI.DEPTH
    selected_mode = 1 if len(MENU_OPTIONS) > 1 else 0
    if current_settings:
        selected_depth = current_settings.get("ai_depth", ChessAI.DEPTH)
        selected_depth = max(MIN_AI_DEPTH, min(MAX_AI_DEPTH, selected_depth))
        selected_mode = _resolve_mode_index(current_settings.get("player_one", True),
                                            current_settings.get("player_two", False))
    title_font = p.font.SysFont("Arial", 48, True, False)
    option_font = p.font.SysFont("Arial", 26, False, False)
    depth_font = p.font.SysFont("Arial", 24, False, False)
    helper_font = p.font.SysFont("Arial", 18, False, False)

    while True:
        mouse_pos = p.mouse.get_pos()
        option_rects = []
        button_width = min(450, screen_width - 100)
        button_height = 56
        base_x = (screen_width - button_width) // 2
        base_y = 140
        vertical_gap = button_height + 16
        for index, option in enumerate(MENU_OPTIONS):
            rect = p.Rect(base_x, base_y + index * vertical_gap, button_width, button_height)
            option_rects.append(rect)
        depth_y = base_y + len(MENU_OPTIONS) * vertical_gap + 20
        depth_minus_rect = p.Rect(base_x, depth_y, 56, 56)
        depth_plus_rect = p.Rect(base_x + button_width - 56, depth_y, 56, 56)
        depth_label_rect = p.Rect(base_x + 70, depth_y, button_width - 140, 56)
        start_button_rect = p.Rect(base_x, depth_y + 90, button_width, button_height)
        resume_button_rect = None
        quit_button_rect = p.Rect(base_x, start_button_rect.bottom + 20, button_width, 48)
        if allow_resume:
            resume_button_rect = p.Rect(base_x, depth_y + 90, button_width, 48)
            start_button_rect = p.Rect(base_x, resume_button_rect.bottom + 16, button_width, button_height)
            quit_button_rect = p.Rect(base_x, start_button_rect.bottom + 20, button_width, 48)

        for event in p.event.get():
            if event.type == p.QUIT:
                p.quit()
                sys.exit()
            elif event.type == p.KEYDOWN:
                if event.key == p.K_ESCAPE:
                    if allow_resume:
                        return None
                    p.quit()
                    sys.exit()
                elif event.key == p.K_DOWN:
                    selected_mode = (selected_mode + 1) % len(MENU_OPTIONS)
                elif event.key == p.K_UP:
                    selected_mode = (selected_mode - 1) % len(MENU_OPTIONS)
                elif event.key == p.K_LEFT:
                    selected_depth = max(MIN_AI_DEPTH, selected_depth - 1)
                elif event.key == p.K_RIGHT:
                    selected_depth = min(MAX_AI_DEPTH, selected_depth + 1)
                elif event.key == p.K_RETURN:
                    chosen = MENU_OPTIONS[selected_mode]
                    return {"player_one": chosen["player_one"],
                            "player_two": chosen["player_two"],
                            "ai_depth": selected_depth,
                            "mode_label": chosen["label"]}
            elif event.type == p.MOUSEBUTTONDOWN and event.button == 1:
                if any(rect.collidepoint(event.pos) for rect in option_rects):
                    for index, rect in enumerate(option_rects):
                        if rect.collidepoint(event.pos):
                            selected_mode = index
                            break
                elif depth_minus_rect.collidepoint(event.pos):
                    selected_depth = max(MIN_AI_DEPTH, selected_depth - 1)
                elif depth_plus_rect.collidepoint(event.pos):
                    selected_depth = min(MAX_AI_DEPTH, selected_depth + 1)
                elif resume_button_rect and resume_button_rect.collidepoint(event.pos):
                    return None
                elif start_button_rect.collidepoint(event.pos):
                    chosen = MENU_OPTIONS[selected_mode]
                    return {"player_one": chosen["player_one"],
                            "player_two": chosen["player_two"],
                            "ai_depth": selected_depth,
                            "mode_label": chosen["label"]}
                elif quit_button_rect.collidepoint(event.pos):
                    p.quit()
                    sys.exit()

        screen.fill(MENU_BG_COLOR)
        title_surface = title_font.render("Python Chess", True, TEXT_COLOR)
        title_rect = title_surface.get_rect(center=((screen_width) // 2, 70))
        screen.blit(title_surface, title_rect)

        helper_surface = helper_font.render("Choose a mode and depth, then start playing.", True, TEXT_COLOR)
        helper_rect = helper_surface.get_rect(center=(screen_width // 2, 110))
        screen.blit(helper_surface, helper_rect)

        for index, option in enumerate(MENU_OPTIONS):
            rect = option_rects[index]
            is_hovered = rect.collidepoint(mouse_pos)
            is_active = index == selected_mode
            draw_menu_button(screen, rect, option["label"], option_font, is_active=is_active, is_hovered=is_hovered)

        draw_menu_button(screen, depth_minus_rect, "-", option_font, is_hovered=depth_minus_rect.collidepoint(mouse_pos))
        draw_menu_button(screen, depth_plus_rect, "+", option_font, is_hovered=depth_plus_rect.collidepoint(mouse_pos))
        depth_surface = depth_font.render(f"AI Depth: {selected_depth}", True, TEXT_COLOR)
        depth_surface_rect = depth_surface.get_rect(center=depth_label_rect.center)
        p.draw.rect(screen, BUTTON_COLOR, depth_label_rect, border_radius=10)
        screen.blit(depth_surface, depth_surface_rect)

        if allow_resume and resume_button_rect:
            draw_menu_button(screen, resume_button_rect, "Resume Game", option_font,
                             is_hovered=resume_button_rect.collidepoint(mouse_pos))

        start_label = "Start Game" if not allow_resume else "Apply & Restart"
        draw_menu_button(screen, start_button_rect, start_label, option_font,
                         is_hovered=start_button_rect.collidepoint(mouse_pos))

        draw_menu_button(screen, quit_button_rect, "Quit", option_font,
                         is_hovered=quit_button_rect.collidepoint(mouse_pos))

        p.display.flip()
        clock.tick(60)


def loadImages():
    """
    Initialize a global directory of images.
    This will be called exactly once in the main.
    """
    pieces = ['wp', 'wR', 'wN', 'wB', 'wK', 'wQ', 'bp', 'bR', 'bN', 'bB', 'bK', 'bQ']
    images_folder = os.path.join(os.path.dirname(__file__), "images")
    for piece in pieces:
        path = os.path.join(images_folder, f"{piece}.png")
        IMAGES[piece] = p.transform.scale(p.image.load(path), (SQUARE_SIZE, SQUARE_SIZE))


def main():
    """
    The main driver for our code.
    This will handle user input and updating the graphics.
    """
    p.init()
    screen = p.display.set_mode((BOARD_WIDTH + MOVE_LOG_PANEL_WIDTH, BOARD_HEIGHT))
    clock = p.time.Clock()
    loadImages()
    status_font = p.font.SysFont("Arial", 18, False, False)
    move_log_font = p.font.SysFont("Arial", 16, False, False)

    game_state = ChessEngine.GameState()
    valid_moves = game_state.getValidMoves()
    move_made = False
    animate = False
    square_selected = ()
    player_clicks = []
    game_over = False
    ai_thinking = False
    move_undone = False
    move_finder_process = None
    return_queue = None

    dragging = False
    drag_has_moved = False
    drag_start_square = ()
    dragging_piece = None
    dragging_render_pos = (0, 0)
    dragging_offset = (0, 0)

    settings = run_menu(screen, clock)
    player_one = settings["player_one"]
    player_two = settings["player_two"]
    ChessAI.DEPTH = settings["ai_depth"]
    mode_label = settings["mode_label"]
    # Auto-enable learned eval if weights exist
    weights_path = os.path.join(os.path.dirname(__file__), "learned_weights.json")
    use_learned_eval = os.path.exists(weights_path)
    try:
        ChessAI.set_learned_mode(use_learned_eval)
    except Exception:
        use_learned_eval = False

    def reset_game_state():
        nonlocal game_state, valid_moves, move_made, animate, square_selected, player_clicks
        nonlocal game_over, move_undone, ai_thinking, move_finder_process, return_queue
        nonlocal dragging, drag_has_moved, drag_start_square, dragging_piece, dragging_render_pos, dragging_offset
        if ai_thinking and move_finder_process:
            move_finder_process.terminate()
            move_finder_process.join()
        ai_thinking = False
        move_finder_process = None
        return_queue = None
        game_state = ChessEngine.GameState()
        valid_moves = game_state.getValidMoves()
        move_made = False
        animate = False
        square_selected = ()
        player_clicks = []
        game_over = False
        move_undone = False
        dragging = False
        drag_has_moved = False
        drag_start_square = ()
        dragging_piece = None
        dragging_render_pos = (0, 0)
        dragging_offset = (0, 0)

    def handle_player_move(start_square, end_square):
        nonlocal move_made, animate, square_selected, player_clicks, dragging
        if start_square == () or end_square == ():
            return False
        if start_square == end_square:
            return False
        if not (0 <= start_square[0] < DIMENSION and 0 <= start_square[1] < DIMENSION):
            return False
        if not (0 <= end_square[0] < DIMENSION and 0 <= end_square[1] < DIMENSION):
            return False
        move = ChessEngine.Move(start_square, end_square, game_state.board)
        for valid_move in valid_moves:
            if move == valid_move:
                game_state.makeMove(valid_move)
                move_made = True
                animate = True
                square_selected = ()
                player_clicks = []
                dragging = False
                return True
        return False

    while True:
        human_turn = (game_state.white_to_move and player_one) or (not game_state.white_to_move and player_two)
        for event in p.event.get():
            if event.type == p.QUIT:
                p.quit()
                sys.exit()
            elif event.type == p.KEYDOWN:
                if event.key == p.K_ESCAPE:
                    dragging = False
                    drag_has_moved = False
                    dragging_piece = None
                    drag_start_square = ()
                    dragging_render_pos = (0, 0)
                    dragging_offset = (0, 0)
                    square_selected = ()
                    player_clicks = []
                    menu_context = {"player_one": player_one, "player_two": player_two, "ai_depth": ChessAI.DEPTH}
                    menu_result = run_menu(screen, clock, menu_context, allow_resume=True)
                    screen.fill(p.Color("white"))
                    if menu_result:
                        player_one = menu_result["player_one"]
                        player_two = menu_result["player_two"]
                        ChessAI.DEPTH = menu_result["ai_depth"]
                        mode_label = menu_result["mode_label"]
                        reset_game_state()
                    continue
                if event.key == p.K_l:
                    use_learned_eval = not use_learned_eval
                    try:
                        ChessAI.set_learned_mode(use_learned_eval)
                    except Exception:
                        use_learned_eval = False
                    continue
                if event.key == p.K_z:
                    if game_state.move_log:
                        game_state.undoMove()
                        move_made = True
                        animate = False
                        game_over = False
                        if ai_thinking and move_finder_process:
                            move_finder_process.terminate()
                            move_finder_process.join()
                            ai_thinking = False
                        move_finder_process = None
                        return_queue = None
                        move_undone = True
                        square_selected = ()
                        player_clicks = []
                        dragging = False
                        dragging_piece = None
                        drag_start_square = ()
                if event.key == p.K_r:
                    reset_game_state()
                    continue
            elif event.type == p.MOUSEBUTTONDOWN and event.button == 1:
                location = event.pos
                if location[0] < BOARD_WIDTH and location[1] < BOARD_HEIGHT:
                    col = location[0] // SQUARE_SIZE
                    row = location[1] // SQUARE_SIZE
                    clicked_square = (row, col)
                    if square_selected == clicked_square:
                        square_selected = ()
                        player_clicks = []
                        dragging = False
                        dragging_piece = None
                        drag_start_square = ()
                        dragging_render_pos = (0, 0)
                        dragging_offset = (0, 0)
                    else:
                        square_selected = clicked_square
                        if human_turn and not game_over:
                            player_clicks.append(clicked_square)
                            piece = game_state.board[row][col]
                            if piece != "--" and piece[0] == ('w' if game_state.white_to_move else 'b'):
                                dragging = True
                                drag_has_moved = False
                                drag_start_square = clicked_square
                                dragging_piece = piece
                                dragging_offset = (location[0] - col * SQUARE_SIZE, location[1] - row * SQUARE_SIZE)
                                dragging_render_pos = (location[0] - dragging_offset[0], location[1] - dragging_offset[1])
                            else:
                                dragging = False
                                dragging_piece = None
                        else:
                            player_clicks = []
                            dragging = False
                            dragging_piece = None
                    if len(player_clicks) == 2 and human_turn and not game_over:
                        if not handle_player_move(player_clicks[0], player_clicks[1]):
                            player_clicks = [square_selected] if square_selected else []
                else:
                    square_selected = ()
                    player_clicks = []
                    dragging = False
                    dragging_piece = None
            elif event.type == p.MOUSEMOTION and dragging:
                dragging_render_pos = (event.pos[0] - dragging_offset[0], event.pos[1] - dragging_offset[1])
                if event.buttons[0]:
                    drag_has_moved = True
            elif event.type == p.MOUSEBUTTONUP and event.button == 1:
                if dragging:
                    drop_pos = event.pos
                    move_success = False
                    if drag_has_moved and human_turn and not game_over:
                        if drop_pos[0] < BOARD_WIDTH and drop_pos[1] < BOARD_HEIGHT:
                            drop_square = (drop_pos[1] // SQUARE_SIZE, drop_pos[0] // SQUARE_SIZE)
                            move_success = handle_player_move(drag_start_square, drop_square)
                            if not move_success:
                                square_selected = drag_start_square
                                player_clicks = [drag_start_square]
                    dragging = False
                    drag_has_moved = False
                    dragging_piece = None
                    dragging_render_pos = (0, 0)
                    dragging_offset = (0, 0)
                    drag_start_square = ()
                else:
                    drag_has_moved = False

        if not game_over and not human_turn and not move_undone:
            if not ai_thinking:
                ai_thinking = True
                return_queue = Queue()
                move_finder_process = Process(target=ChessAI.findBestMove,
                                              args=(game_state, valid_moves, return_queue))
                move_finder_process.start()
            elif move_finder_process and not move_finder_process.is_alive():
                ai_move = return_queue.get() if return_queue else None
                if ai_move is None:
                    ai_move = ChessAI.findRandomMove(valid_moves)
                game_state.makeMove(ai_move)
                move_made = True
                animate = True
                ai_thinking = False
                move_finder_process = None
                return_queue = None

        if move_made:
            if animate:
                animateMove(game_state.move_log[-1], screen, game_state.board, clock)
            valid_moves = game_state.getValidMoves()
            move_made = False
            animate = False
            move_undone = False

        drag_info = None
        if dragging_piece and dragging:
            drag_info = {"piece": dragging_piece,
                         "position": (dragging_render_pos[0], dragging_render_pos[1]),
                         "start_square": drag_start_square}

        drawGameState(screen, game_state, valid_moves, square_selected, drag_info)

        status_lines = build_status_lines(game_state, ai_thinking, mode_label)
        drawMoveLog(screen, game_state, move_log_font, status_font, status_lines)

        if game_state.checkmate:
            game_over = True
            if game_state.white_to_move:
                drawEndGameText(screen, "Black wins by checkmate")
            else:
                drawEndGameText(screen, "White wins by checkmate")
        elif game_state.stalemate:
            game_over = True
            drawEndGameText(screen, "Stalemate")

        clock.tick(MAX_FPS)
        p.display.flip()


def drawGameState(screen, game_state, valid_moves, square_selected, dragging_info=None):
    """
    Responsible for all the graphics within current game state.
    """
    drawBoard(screen)
    highlightSquares(screen, game_state, valid_moves, square_selected)
    dragging_square = None
    if dragging_info and dragging_info.get("start_square"):
        dragging_square = dragging_info["start_square"]
    drawPieces(screen, game_state.board, dragging_square)
    if dragging_info and dragging_info.get("piece"):
        piece = dragging_info["piece"]
        position = dragging_info.get("position", (0, 0))
        screen.blit(IMAGES[piece], p.Rect(position[0], position[1], SQUARE_SIZE, SQUARE_SIZE))


def drawBoard(screen):
    """
    Draw the squares on the board.
    The top left square is always light.
    """
    global colors
    colors = [p.Color(240, 217, 181), p.Color(181, 136, 99)]
    for row in range(DIMENSION):
        for column in range(DIMENSION):
            color = colors[((row + column) % 2)]
            p.draw.rect(screen, color, p.Rect(column * SQUARE_SIZE, row * SQUARE_SIZE, SQUARE_SIZE, SQUARE_SIZE))


def highlightSquares(screen, game_state, valid_moves, square_selected):
    """
    Highlight square selected and moves for piece selected.
    """
    if (len(game_state.move_log)) > 0:
        last_move = game_state.move_log[-1]
        s = p.Surface((SQUARE_SIZE, SQUARE_SIZE))
        s.set_alpha(90)
        s.fill(p.Color('darkgreen'))
        screen.blit(s, (last_move.end_col * SQUARE_SIZE, last_move.end_row * SQUARE_SIZE))
        start_surface = p.Surface((SQUARE_SIZE, SQUARE_SIZE))
        start_surface.set_alpha(60)
        start_surface.fill(p.Color('lightgreen'))
        screen.blit(start_surface, (last_move.start_col * SQUARE_SIZE, last_move.start_row * SQUARE_SIZE))
    if square_selected != ():
        row, col = square_selected
        if game_state.board[row][col][0] == (
                'w' if game_state.white_to_move else 'b'):  # square_selected is a piece that can be moved
            # highlight selected square
            s = p.Surface((SQUARE_SIZE, SQUARE_SIZE))
            s.set_alpha(100)  # transparency value 0 -> transparent, 255 -> opaque
            s.fill(p.Color(106, 168, 79))
            screen.blit(s, (col * SQUARE_SIZE, row * SQUARE_SIZE))
            # highlight moves from that square
            s.fill(p.Color(246, 246, 105))
            for move in valid_moves:
                if move.start_row == row and move.start_col == col:
                    screen.blit(s, (move.end_col * SQUARE_SIZE, move.end_row * SQUARE_SIZE))


def drawPieces(screen, board, skip_square=None):
    """
    Draw the pieces on the board using the current game_state.board
    """
    for row in range(DIMENSION):
        for column in range(DIMENSION):
            if skip_square and (row, column) == skip_square:
                continue
            piece = board[row][column]
            if piece != "--":
                screen.blit(IMAGES[piece], p.Rect(column * SQUARE_SIZE, row * SQUARE_SIZE, SQUARE_SIZE, SQUARE_SIZE))


def drawMoveLog(screen, game_state, font, status_font, status_lines):
    """
    Draws the move log.

    """
    move_log_rect = p.Rect(BOARD_WIDTH, 0, MOVE_LOG_PANEL_WIDTH, MOVE_LOG_PANEL_HEIGHT)
    p.draw.rect(screen, p.Color('black'), move_log_rect)
    padding = 6
    text_y = padding
    for line in status_lines:
        status_surface = status_font.render(line, True, p.Color('white'))
        screen.blit(status_surface, move_log_rect.move(padding, text_y))
        text_y += status_surface.get_height() + 4

    move_log = game_state.move_log
    move_texts = []
    for i in range(0, len(move_log), 2):
        move_string = str(i // 2 + 1) + '. ' + str(move_log[i]) + " "
        if i + 1 < len(move_log):
            move_string += str(move_log[i + 1]) + "  "
        move_texts.append(move_string)

    moves_per_row = 3
    line_spacing = 2
    text_y += padding
    for i in range(0, len(move_texts), moves_per_row):
        text = ""
        for j in range(moves_per_row):
            if i + j < len(move_texts):
                text += move_texts[i + j]

        text_object = font.render(text, True, p.Color('white'))
        text_location = move_log_rect.move(padding, text_y)
        screen.blit(text_object, text_location)
        text_y += text_object.get_height() + line_spacing


def drawEndGameText(screen, text):
    font = p.font.SysFont("Helvetica", 32, True, False)
    text_object = font.render(text, False, p.Color("gray"))
    text_location = p.Rect(0, 0, BOARD_WIDTH, BOARD_HEIGHT).move(BOARD_WIDTH / 2 - text_object.get_width() / 2,
                                                                 BOARD_HEIGHT / 2 - text_object.get_height() / 2)
    screen.blit(text_object, text_location)
    text_object = font.render(text, False, p.Color('black'))
    screen.blit(text_object, text_location.move(2, 2))


def build_status_lines(game_state, ai_thinking, mode_label):
    lines = []
    if game_state.checkmate:
        if game_state.white_to_move:
            lines.append("Black wins by checkmate")
        else:
            lines.append("White wins by checkmate")
    elif game_state.stalemate:
        lines.append("Stalemate")
    else:
        mover = "White" if game_state.white_to_move else "Black"
        status = f"{mover} to move"
        if game_state.in_check:
            status += " (check)"
        lines.append(status)
        if ai_thinking:
            lines.append("AI is thinking...")
    eval_mode = "learned" if getattr(ChessAI, "USE_LEARNED_EVAL", False) else "handcrafted"
    lines.append(f"Mode: {mode_label} | Depth: {ChessAI.DEPTH} | Eval: {eval_mode}")
    return lines


def animateMove(move, screen, board, clock):
    """
    Animating a move
    """
    global colors
    d_row = move.end_row - move.start_row
    d_col = move.end_col - move.start_col
    frames_per_square = 10  # frames to move one square
    frame_count = (abs(d_row) + abs(d_col)) * frames_per_square
    for frame in range(frame_count + 1):
        row, col = (move.start_row + d_row * frame / frame_count, move.start_col + d_col * frame / frame_count)
        drawBoard(screen)
        drawPieces(screen, board)
        # erase the piece moved from its ending square
        color = colors[(move.end_row + move.end_col) % 2]
        end_square = p.Rect(move.end_col * SQUARE_SIZE, move.end_row * SQUARE_SIZE, SQUARE_SIZE, SQUARE_SIZE)
        p.draw.rect(screen, color, end_square)
        # draw captured piece onto rectangle
        if move.piece_captured != '--':
            if move.is_enpassant_move:
                enpassant_row = move.end_row + 1 if move.piece_captured[0] == 'b' else move.end_row - 1
                end_square = p.Rect(move.end_col * SQUARE_SIZE, enpassant_row * SQUARE_SIZE, SQUARE_SIZE, SQUARE_SIZE)
            screen.blit(IMAGES[move.piece_captured], end_square)
        # draw moving piece
        screen.blit(IMAGES[move.piece_moved], p.Rect(col * SQUARE_SIZE, row * SQUARE_SIZE, SQUARE_SIZE, SQUARE_SIZE))
        p.display.flip()
        clock.tick(60)


if __name__ == "__main__":
    main()
