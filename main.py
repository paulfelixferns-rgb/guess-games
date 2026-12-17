import chess
import random
from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

app = FastAPI(title="Games")
templates = Jinja2Templates(directory="templates")
import os
from datetime import datetime, timedelta, timezone
import psycopg
from starlette.concurrency import run_in_threadpool

DATABASE_URL = os.environ.get("DATABASE_URL")
IST = timezone(timedelta(hours=5, minutes=30))

def init_db():
    with psycopg.connect(DATABASE_URL, connect_timeout=10) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS page_views (
                day DATE NOT NULL,
                page TEXT NOT NULL,
                views INTEGER NOT NULL DEFAULT 0,
                PRIMARY KEY (day, page)
            )
        """)

try:
    init_db()
except Exception as e:
    print("stats init error:", e)

def record_view(page):
    today = datetime.now(IST).date()
    try:
        with psycopg.connect(DATABASE_URL, connect_timeout=10) as conn:
            conn.execute(
                """INSERT INTO page_views (day, page, views) VALUES (%s, %s, 1)
                   ON CONFLICT (day, page)
                   DO UPDATE SET views = page_views.views + 1""",
                (today, page),
            )
    except Exception as e:
        print("stats error:", e)

def load_stats():
    data = {}
    try:
        with psycopg.connect(DATABASE_URL, connect_timeout=10) as conn:
            rows = conn.execute(
                "SELECT day, page, views FROM page_views ORDER BY day"
            ).fetchall()
        for day, page, views in rows:
            data.setdefault(day.strftime("%Y-%m-%d"), {})[page] = views
    except Exception as e:
        print("stats load error:", e)
    return data

@app.middleware("http")
async def count_views(request: Request, call_next):
    response = await call_next(request)
    path = request.url.path
    is_html = response.headers.get("content-type", "").startswith("text/html")
    if request.method == "GET" and response.status_code == 200 and is_html and path != "/stats":
        await run_in_threadpool(record_view, path)
    return response


# Guess the Number
secret_number = random.randint(1, 100)
attempts = 0
message = "Guess a number from 1 to 100."
game_won = False

# Tic Tac Toe
board = [""] * 9
current_player = "X"
winner = None
game_over = False
tic_tac_toe_difficulty = "easy"

# Rock Paper Scissors
rps_player_choice = ""
rps_computer_choice = ""
rps_result = ""

# Dice Roller
dice_result = 0
dice_message = "Click Roll Dice to play."

# Coin Toss
coin_result = ""
coin_message = "Click Toss Coin to play."

# Quiz Game
quiz_questions = [
    {"question": "What is 7 + 8?", "options": ["13", "14", "15", "16"], "answer": "15"},
    {"question": "Which planet is known as the Red Planet?", "options": ["Earth", "Mars", "Venus", "Jupiter"], "answer": "Mars"},
    {"question": "What is the capital of India?", "options": ["Mumbai", "Kolkata", "New Delhi", "Chennai"], "answer": "New Delhi"},
    {"question": "How many days are there in a week?", "options": ["5", "6", "7", "8"], "answer": "7"},
    {"question": "Which is the largest ocean?", "options": ["Atlantic", "Indian", "Arctic", "Pacific"], "answer": "Pacific"},
    {"question": "What is 9 × 6?", "options": ["54", "56", "58", "63"], "answer": "54"},
    {"question": "Which animal is known as the King of the Jungle?", "options": ["Tiger", "Lion", "Elephant", "Leopard"], "answer": "Lion"},
    {"question": "What color do you get when you mix blue and yellow?", "options": ["Green", "Purple", "Orange", "Brown"], "answer": "Green"},
    {"question": "How many continents are there?", "options": ["5", "6", "7", "8"], "answer": "7"},
    {"question": "Which gas do plants absorb?", "options": ["Oxygen", "Nitrogen", "Carbon dioxide", "Hydrogen"], "answer": "Carbon dioxide"},
    {"question": "What is the boiling point of water in Celsius?", "options": ["50", "80", "100", "120"], "answer": "100"},
    {"question": "Which is the smallest planet in our solar system?", "options": ["Mercury", "Mars", "Venus", "Pluto"], "answer": "Mercury"},
    {"question": "What is 100 ÷ 4?", "options": ["20", "25", "30", "40"], "answer": "25"},
    {"question": "Which bird cannot fly?", "options": ["Eagle", "Penguin", "Parrot", "Sparrow"], "answer": "Penguin"},
    {"question": "What is the national animal of India?", "options": ["Lion", "Tiger", "Elephant", "Peacock"], "answer": "Tiger"},
    {"question": "How many players are there in a cricket team?", "options": ["9", "10", "11", "12"], "answer": "11"}
]

quiz_index = 0
quiz_score = 0
quiz_message = "Choose the correct answer."
quiz_finished = False
quiz_game_questions = []

WINNING_COMBINATIONS = [
    [0, 1, 2], [3, 4, 5], [6, 7, 8],
    [0, 3, 6], [1, 4, 7], [2, 5, 8],
    [0, 4, 8], [2, 4, 6]
]

# Chess
chess_board = chess.Board()
chess_difficulty = "easy"
chess_message = "You are White. Select a piece, then select a square."
chess_game_over = False

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"request": request}
    )

@app.get("/guess", response_class=HTMLResponse)
async def guess_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="guess.html",
        context={
            "request": request,
            "message": message,
            "attempts": attempts,
            "game_won": game_won
        }
    )

@app.post("/guess", response_class=HTMLResponse)
async def guess(request: Request, number: int = Form(...)):
    global secret_number, attempts, message, game_won

    if game_won:
        message = "Game over. Start a new game."
    else:
        attempts += 1
        if number < secret_number:
            message = "Too low. Try again."
        elif number > secret_number:
            message = "Too high. Try again."
        else:
            message = f"Correct! You guessed it in {attempts} attempts."
            game_won = True

    return templates.TemplateResponse(
        request=request,
        name="guess.html",
        context={
            "request": request,
            "message": message,
            "attempts": attempts,
            "game_won": game_won
        }
    )

@app.post("/guess/new")
async def new_guess_game():
    global secret_number, attempts, message, game_won
    secret_number = random.randint(1, 100)
    attempts = 0
    message = "New game started. Guess a number from 1 to 100."
    game_won = False
    return RedirectResponse(url="/guess", status_code=303)

@app.get("/tic-tac-toe", response_class=HTMLResponse)
async def tic_tac_toe_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="tictactoe.html",
        context={
            "request": request,
            "board": board,
            "current_player": current_player,
            "winner": winner,
            "game_over": game_over,
            "difficulty": tic_tac_toe_difficulty
        }
    )

@app.post("/tic-tac-toe/difficulty")
async def set_difficulty(request: Request, difficulty: str = Form(...)):
    global tic_tac_toe_difficulty
    tic_tac_toe_difficulty = difficulty
    return RedirectResponse(url="/tic-tac-toe", status_code=303)

@app.post("/tic-tac-toe/move/{position}")
async def move(request: Request, position: int):
    global current_player, winner, game_over, tic_tac_toe_difficulty

    if not game_over and board[position] == "":
        board[position] = "X"
        check_tic_tac_toe_winner()

        if not game_over:
            computer_move()

        if not game_over:
            current_player = "X"

    return RedirectResponse(url="/tic-tac-toe", status_code=303)

@app.post("/tic-tac-toe/reset")
async def reset_game():
    global board, current_player, winner, game_over
    board = [""] * 9
    current_player = "X"
    winner = None
    game_over = False
    return RedirectResponse(url="/tic-tac-toe", status_code=303)


def check_tic_tac_toe_winner():
    global winner, game_over

    for a, b, c in WINNING_COMBINATIONS:
        if board[a] and board[a] == board[b] == board[c]:
            winner = board[a]
            game_over = True
            return

    if "" not in board:
        winner = "Draw"
        game_over = True


def available_moves():
    return [i for i, cell in enumerate(board) if cell == ""]


def find_winning_move(player):
    for position in available_moves():
        board[position] = player

        for a, b, c in WINNING_COMBINATIONS:
            if board[a] == board[b] == board[c] == player:
                board[position] = ""
                return position

        board[position] = ""

    return None


def minimax(current_player):
    winner_result = get_winner_without_changing_state()

    if winner_result == "O":
        return 1
    if winner_result == "X":
        return -1

    moves = available_moves()

    if not moves:
        return 0

    if current_player == "O":
        best_score = -2

        for position in moves:
            board[position] = "O"
            score = minimax("X")
            board[position] = ""

            best_score = max(best_score, score)

        return best_score

    best_score = 2

    for position in moves:
        board[position] = "X"
        score = minimax("O")
        board[position] = ""

        best_score = min(best_score, score)

    return best_score


def get_winner_without_changing_state():
    for a, b, c in WINNING_COMBINATIONS:
        if board[a] and board[a] == board[b] == board[c]:
            return board[a]

    if "" not in board:
        return "Draw"

    return None


def computer_move():
    global winner, game_over

    if game_over:
        return

    moves = available_moves()

    if not moves:
        return

    if tic_tac_toe_difficulty == "easy":
        position = random.choice(moves)

    elif tic_tac_toe_difficulty == "medium":
        winning_move = find_winning_move("O")

        if winning_move is not None:
            position = winning_move
        else:
            blocking_move = find_winning_move("X")

            if blocking_move is not None:
                position = blocking_move
            elif random.random() < 0.3:
                position = random.choice(moves)
            else:
                position = random.choice(moves)

    else:
        winning_move = find_winning_move("O")

        if winning_move is not None:
            position = winning_move
        else:
            blocking_move = find_winning_move("X")

            if blocking_move is not None:
                position = blocking_move
            else:
                best_score = -2
                position = moves[0]

                for move_position in moves:
                    board[move_position] = "O"
                    score = minimax("X")
                    board[move_position] = ""

                    if score > best_score:
                        best_score = score
                        position = move_position

    board[position] = "O"
    check_tic_tac_toe_winner()
    
@app.get("/rock-paper-scissors", response_class=HTMLResponse)
async def rock_paper_scissors_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="rockpaperscissors.html",
        context={
            "request": request,
            "player_choice": rps_player_choice,
            "computer_choice": rps_computer_choice,
            "result": rps_result
        }
    )

@app.post("/rock-paper-scissors/play")
async def play_rock_paper_scissors(request: Request, choice: str = Form(...)):
    global rps_player_choice, rps_computer_choice, rps_result

    choices = ["Rock", "Paper", "Scissors"]
    rps_player_choice = choice
    rps_computer_choice = random.choice(choices)

    if rps_player_choice == rps_computer_choice:
        rps_result = "It is a draw!"
    elif (
        (rps_player_choice == "Rock" and rps_computer_choice == "Scissors") or
        (rps_player_choice == "Paper" and rps_computer_choice == "Rock") or
        (rps_player_choice == "Scissors" and rps_computer_choice == "Paper")
    ):
        rps_result = "You win!"
    else:
        rps_result = "Computer wins!"

    return RedirectResponse(url="/rock-paper-scissors", status_code=303)

@app.get("/dice", response_class=HTMLResponse)
async def dice_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="dice.html",
        context={
            "request": request,
            "dice_result": dice_result,
            "dice_message": dice_message
        }
    )

@app.post("/dice/roll")
async def roll_dice():
    global dice_result, dice_message
    dice_result = random.randint(1, 6)
    dice_message = f"You rolled {dice_result}!"
    return RedirectResponse(url="/dice", status_code=303)
@app.get("/coin-toss", response_class=HTMLResponse)
async def coin_toss_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="cointoss.html",
        context={
            "request": request,
            "coin_result": coin_result,
            "coin_message": coin_message
        }
    )

@app.post("/coin-toss/flip")
async def flip_coin():
    global coin_result, coin_message
    coin_result = random.choice(["Heads", "Tails"])
    coin_message = f"The coin landed on {coin_result}!"
    return RedirectResponse(url="/coin-toss", status_code=303)

@app.get("/quiz", response_class=HTMLResponse)
async def quiz_page(request: Request):
    global quiz_game_questions

    if not quiz_game_questions:
        quiz_game_questions = random.sample(quiz_questions, 4)

    question = None

    if not quiz_finished:
        question = quiz_game_questions[quiz_index]

    return templates.TemplateResponse(
        request=request,
        name="quiz.html",
        context={
            "request": request,
            "question": question,
            "quiz_index": quiz_index,
            "quiz_score": quiz_score,
            "quiz_message": quiz_message,
            "quiz_finished": quiz_finished,
            "total_questions": len(quiz_game_questions)
        }
    )

@app.post("/quiz/answer")
async def quiz_answer(request: Request, answer: str = Form(...)):
    global quiz_index, quiz_score, quiz_message, quiz_finished

    if not quiz_finished:
        correct_answer = quiz_game_questions[quiz_index]["answer"]

        if answer == correct_answer:
            quiz_score += 1
            quiz_message = "Correct!"
        else:
            quiz_message = f"Wrong! The correct answer was {correct_answer}."

        quiz_index += 1

        if quiz_index >= len(quiz_game_questions):
            quiz_finished = True
            quiz_message = f"Quiz finished! Your score is {quiz_score} out of {len(quiz_game_questions)}."

    return RedirectResponse(url="/quiz", status_code=303)

@app.post("/quiz/reset")
async def quiz_reset():
    global quiz_index, quiz_score, quiz_message, quiz_finished, quiz_game_questions

    quiz_game_questions = random.sample(quiz_questions, 4)
    quiz_index = 0
    quiz_score = 0
    quiz_message = "Choose the correct answer."
    quiz_finished = False

    return RedirectResponse(url="/quiz", status_code=303)

@app.get("/memory-match", response_class=HTMLResponse)
async def memory_match_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="memory.html",
        context={"request": request}
    )

@app.get("/maze", response_class=HTMLResponse)
async def maze_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="maze.html",
        context={"request": request}
    )
@app.get("/chess", response_class=HTMLResponse)
async def chess_page(request: Request):
    selected_square = request.query_params.get("selected")

    selected = None
    legal_moves = []

    if selected_square is not None:
        try:
            selected = int(selected_square)

            if chess_board.piece_at(selected) and chess_board.piece_at(selected).color == chess.WHITE:
                legal_moves = [
                    move.to_square
                    for move in chess_board.legal_moves
                    if move.from_square == selected
                ]
        except:
            selected = None

    return templates.TemplateResponse(
    request=request,
    name="chess.html",
    context={
        "request": request,
        "board": chess_board,
        "message": chess_message,
        "difficulty": chess_difficulty,
        "game_over": chess_game_over,
        "selected": selected,
        "legal_moves": legal_moves,
        "chess": chess
    }
)

@app.post("/chess/difficulty")
async def set_chess_difficulty(request: Request, difficulty: str = Form(...)):
    global chess_difficulty
    chess_difficulty = difficulty
    return RedirectResponse(url="/chess", status_code=303)

@app.get("/chess/select/{square}")
async def select_chess_piece(request: Request, square: int):
    return RedirectResponse(url=f"/chess?selected={square}", status_code=303)

@app.get("/chess/move/{square}")
async def make_chess_move(request: Request, square: int, selected: int):
    global chess_board, chess_message, chess_game_over

    move = chess.Move(selected, square)

    if move in chess_board.legal_moves:
        chess_board.push(move)

        if not chess_board.is_game_over():
            computer_chess_move()

        if chess_board.is_checkmate():
            chess_message = "Checkmate! Computer wins."
            chess_game_over = True
        elif chess_board.is_stalemate():
            chess_message = "Stalemate! The game is a draw."
            chess_game_over = True
        elif chess_board.is_check():
            chess_message = "Your king is in check!"
        else:
            chess_message = "Your move."
    else:
        chess_message = "That is not a legal move. Try again."

    return RedirectResponse(url="/chess", status_code=303)

@app.post("/chess/reset")
async def reset_chess():
    global chess_board, chess_message, chess_game_over
    chess_board = chess.Board()
    chess_message = "New chess game started. You are White."
    chess_game_over = False
    return RedirectResponse(url="/chess", status_code=303)


def computer_chess_move():
    global chess_message

    legal_moves = list(chess_board.legal_moves)

    if not legal_moves:
        return

    if chess_difficulty == "easy":
        move = random.choice(legal_moves)

    elif chess_difficulty == "medium":
        capture_moves = [
            move for move in legal_moves
            if chess_board.is_capture(move)
        ]

        if capture_moves:
            move = random.choice(capture_moves)
        else:
            move = random.choice(legal_moves)

    else:
        best_move = None
        best_score = -9999

        for move in legal_moves:
            chess_board.push(move)
            score = -evaluate_chess_board()
            chess_board.pop()

            if score > best_score:
                best_score = score
                best_move = move

        move = best_move if best_move else random.choice(legal_moves)

    chess_board.push(move)


def evaluate_chess_board():
    piece_values = {
        chess.PAWN: 1,
        chess.KNIGHT: 3,
        chess.BISHOP: 3,
        chess.ROOK: 5,
        chess.QUEEN: 9,
        chess.KING: 0
    }

    score = 0

    for square, piece in chess_board.piece_map().items():
        value = piece_values[piece.piece_type]

        if piece.color == chess.BLACK:
            score += value
        else:
            score -= value

    return score
@app.get("/snooker", response_class=HTMLResponse)
async def snooker_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="snooker.html",
        context={"request": request}
    )

@app.get("/carrom", response_class=HTMLResponse)
async def carrom_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="carrom.html",
        context={"request": request}
    )
@app.get("/stats", response_class=HTMLResponse)
async def stats_page():
    data = load_stats()
    pages = sorted({p for d in data.values() for p in d})
    head = "".join(f"<th>{'Home' if p == '/' else p.strip('/')}</th>" for p in pages)
    rows = ""
    for day in sorted(data, reverse=True):
        cells = "".join(f"<td>{data[day].get(p, 0)}</td>" for p in pages)
        rows += f"<tr><td>{day}</td>{cells}<td><b>{sum(data[day].values())}</b></td></tr>"
    totals = "".join(f"<td><b>{sum(d.get(p, 0) for d in data.values())}</b></td>" for p in pages)
    grand = sum(sum(d.values()) for d in data.values())
    html = f"""
    <html><head>
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Stats</title>
    <style>
        body {{ font-family: Arial; background: #d9f2d9; padding: 10px; text-align: center; }}
        .box {{ background: white; padding: 12px; border-radius: 12px; overflow-x: auto; }}
        table {{ border-collapse: collapse; margin: auto; }}
        th, td {{ border: 1px solid #ccc; padding: 6px 10px; font-size: 14px; }}
        th {{ background: #e2e8f0; }}
    </style></head>
    <body><div class="box">
    <h2>Daywise Page Views</h2>
    <table>
        <tr><th>Date</th>{head}<th>Total</th></tr>
        {rows}
        <tr><td><b>All days</b></td>{totals}<td><b>{grand}</b></td></tr>
    </table>
    <p><a href="/">Back to Games</a></p>
    </div></body></html>
    """
    return HTMLResponse(html)
