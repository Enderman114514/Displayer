# encoding: utf-8
# Made by Enderman114514
from sys import path
import asyncio
import os

if os.path.abspath("..") not in path:
    path.append(os.path.abspath(".."))  # 导包

import pygame
from os import path
from sys import argv
from json import load
from tqdm import tqdm
from time import time, sleep
from threading import Thread
from pygame.mixer import music
from concurrent.futures import ThreadPoolExecutor

from displayer import *

cwd: str = path.dirname(argv[0])
if cwd: os.chdir(cwd)

# 解决内存占用过高的原因
class _Frame:
    color: list[str] = [[]]
    row: int = 0
    col: int = 0

    def __init__(self, row: int, col: int, data: list[str]) -> None:
        self.row = row
        self.col = col
        self.color = data

    async def draw(self) -> None:
        frame: Frame = Frame(self.row, self.col, [[Color(ord(j), ord(j), ord(j)) for j in i] for i in self.color])
        frame.draw(0, 0)
        del frame

class _Word:
    time: float  = 0.0
    content: str = ""

    def __init__(self, t: float, w: str):
        self.time = t
        self.content = w

    def __str__(self):
        return self.content

    def __repr__(self):
        return self.content


# 神秘小常量（单位：s）
# F_TIME: float = 0.02248125
F_TIME: float = 0.022875
D_TIME: float = 10 / 3  # 单位：cs
FRAMES_PATH: str = "frames"  # 帧信息
WORDS_FILE: str = "ba.json"  # 歌词文件
# MUSIC_FILE: str = "ba.mid" # MIDI文件
MUSIC_FILE: str = "ba.mp3"   # 音乐文件
SUBTITLE_POS: int = 30 + 3
LENGTH: int = 21739  # 注：该程序的时间单位默认为cs

args:     list[str] = argv[1:]
mute:     bool = "-m" in args or not path.exists(MUSIC_FILE)     # 是否禁音
noWord:   bool = "-w" in args or not path.exists(WORDS_FILE)    # 是否显示歌词
autoplay: bool = "-p" not in args                               # 是否自动播放
if "-h" in args or "-?" in args:  # 帮助
    os.system("title [HELP] Bad Apple!! in Terminal")
    print("=" * 10)
    print("Bad Apple Player - by Enderman114514")
    print("Usage: python3 ba.py [options]")
    print("=" * 10)
    print("Options: ")
    print(" -h / -? Show the help")
    print(" -m Play without music")
    print(" -w Play without words")
    print(" -p Disable auto playing")
    exit(0)

# 若没有帧
if not path.exists(FRAMES_PATH):
    print(f"\033[{RED_16}mERROR: Fail to load frame files. Program will exit.\033[{CLEAR}m")
    exit(1)
print(f"\033[{CYAN_16}mHINT: You can use `-h` or `-?` to show the usage.\033[{CLEAR}m")


pygame.init()
pause = False

# 是否强制禁音（无MIDI文件）
if path.exists(MUSIC_FILE):
    music.load(MUSIC_FILE)
    music.set_volume(0.2)
else:
    print(f"\033[{YELLOW_16}mWARN: Fail to load midi file. Program will play without music.\033[{CLEAR}m")

# 是否强制隐藏歌词（无歌词文件）
if not path.exists(WORDS_FILE):
    print(f"\033[{YELLOW_16}mWARN: Fail to load words file. Program will play without words.\033[{CLEAR}m")

# 准备读帧
files: list[str] = os.listdir(FRAMES_PATH)
frames: list[_Frame] = [_Frame(0, 0, [""])] * len(files)
words: list[_Word] = []

files.sort()

def quit() -> None:
    clear()
    setCursor(True)
    pygame.quit()
    exit(0)

def processFrame(index: int) -> None:
    """
    处理一帧
    :param index: 帧编号
    :return: 棍母
    """
    with open(os.path.join(FRAMES_PATH, files[index]), "rb") as f:
        frameText: list[str] = f.read().decode("utf-8").split("\u4514")[1: -2]
        frames[index] = _Frame(len(frameText), len(frameText[0]), frameText)

def processFrames() -> None:
    """
    处理全部帧
    :return: 棍母
    """
    os.system("title [PROCESSING] Bad Apple!! in Terminal")
    print("\aProcessing...\nType ^C to quit.")
    try: ThreadPoolExecutor(max_workers=5).map(processFrame, tqdm(range(len(files))))
    except KeyboardInterrupt: quit()

def processWords() -> None:
    """
    处理歌词
    :return: 棍母
    """
    global words

    with open(WORDS_FILE, encoding="utf-8") as f:
        texts: list[Union[str, int]] = load(f)
        for t, w in texts: words.append(_Word(t, w))

def printWords(start: float) -> None:
    """
    打印歌词
    :param start: 开始时间，用于计时
    :return: 棍母
    """
    last: float = time() * 100 - start + 42
    i: int = 0
    while i < len(words):
        try:
            while pause: pass
            sleep((words[i].time - last) / 100)
            while pause: pass
            print(f"\033[{SUBTITLE_POS};1H", " " * 91, sep="")
            print(f"\033[{SUBTITLE_POS};1H", words[i])
            last = time() * 100 - start + 42
            i += 1
        except Exception: pass

def play() -> None:
    """
    播放
    :return: 棍母
    """
    global pause

    # 设置标题 & 光标
    os.system("title Bad Apple!! in Terminal")
    clear()
    setCursor(False)
    start: float = time() * 100
    now: float = start
    i: int = 0

    # 播放
    if not mute: music.play()
    Thread(target=printWords, args=(start, ), daemon=True).start()

    while i < len(frames):
        try:
            # 绘制当前帧
            if time() * 100 - now >= D_TIME:
                asyncio.run(frames[i].draw())
                #now = time() * 100
                now += D_TIME
                i += 1
        except KeyboardInterrupt:
            # 处理 ^C（暂停
            if not mute: music.pause()  # 暂停音乐
            setCursor(True)
            pause = True
            try:
                os.system("title [PAUSE] Bad Apple!! in Terminal")
                # 是否继续
                if "y" in input(f"\033[{SUBTITLE_POS};1H Are you sure to quit? (y|n) {' ' * 80} \033[{SUBTITLE_POS};30H").lower():
                    return  # 退出
                # 继续播放
                print(f"\033[{SUBTITLE_POS};1H" + " " * 80)
                setCursor(False)
                pause = False
                now = time() * 100
                if not mute: music.unpause()
            except KeyboardInterrupt: return  # 二次 ^C

if __name__ == '__main__':
    if not noWord: processWords()
    processFrames()
    if not autoplay: 
        os.system("title [PROCESSED] Bad Apple!! in Terminal")
        print(f"\033[{PURPLE_16}mPress any keys to play\033[{CLEAR}m")
        os.system("pause > nul")
    try: play()
    finally: quit()
