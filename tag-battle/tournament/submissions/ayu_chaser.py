import math
from engine import move, save_data, load_data, get_config

import random
from typing import Iterable

import os
import random
import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim

class QNetwork(nn.Module):
    def __init__(self, obs_dim = 13, action_dim = 8):
        super(QNetwork, self).__init__()
        self.fc = nn.Sequential(
            nn.Linear(obs_dim, 64),
            nn.ReLU(),
            nn.Linear(64, 64),
            nn.ReLU(),
            nn.Linear(64, action_dim)
        )
    def forward(self, x):
        return self.fc(x)
q_net = QNetwork()
q_net.load_state_dict(torch.load('trained_q_05.pth'))
def rotate_matrix(angle: float) -> tuple[float, float, float, float]:
    return np.array([
        [np.cos(angle), -np.sin(angle)],
        [np.sin(angle), np.cos(angle)],
    ])

def commander(chasers: dict, runners: dict, turn: int):
    """
    毎ターン呼び出される司令官関数。

    Args:
        chasers: {鬼ID: (x, y), ...} 全ての鬼の位置
        runners: {逃走者ID: (x, y), ...} 生存している逃走者の位置
        turn: 現在のターン数 (0, 1, 2, ...)
    """
    config = get_config()

    if not runners:
        return
    
    if turn % 1000 > 980:
        return

    # 1. 前ターンの記憶データをロード（初回は None なので辞書を初期化）
    memory = load_data()
    if memory is None:
        memory = dict(zip(list(range(len(chasers))),[-1]*len(chasers)))

    # 2. 各鬼と逃げの割当先

    for cid in range(0, len(chasers), 2):
        def nearest_chaser(c_id):
            cx, cy = chasers[c_id]
            id = None
            # 範囲内で一番近いものを追う
            min_dist = float("inf")
            for rid, (rx, ry) in runners.items():
                dist = math.hypot(rx - cx, ry - cy)
                if dist < min_dist:
                    min_dist = dist
                    id = rid
            return (min_dist, id)
        if cid == len(chasers) - 1:
            dist, id = nearest_chaser(cid)
            move(cid, runners[id][0], runners[id][1])
            continue
        else:
            cx0, cy0 = chasers[cid]
            cx1, cy1 = chasers[cid + 1]
            dist0, id0 = nearest_chaser(cid)
            dist1, id1 = nearest_chaser(cid+1)
            if min(dist0, dist1) < 0.08:
                if dist0 < dist1:
                    rid0 = id0
                else:
                    rid0 = id1
                rid1 = rid0
                memory[cid] = rid0
                memory[cid+1] = rid0
            elif turn % 10 == 9 or not ((memory[cid] in runners.keys()) and (memory[cid+1] in runners.keys())):
                rid0 = id0
                rid1 = id1
                memory[cid]=rid0
                memory[cid+1]=rid1
            else:
                rid0 = memory[cid]
                rid1 = memory[cid+1]
                
            rx0, ry0 = runners[rid0]
            rx1, ry1 = runners[rid1]
            cdist = math.hypot(cx1 - cx0, cy1 - cy0)

            # 0番の方
            nige0 = [rx0 - cx0, ry0 - cy0, math.hypot(rx0 - cx0, ry0 - cy0), 1]
            nige1 = [0.,0.,1.,0.] if rid0 == rid1 else [rx1 - cx0, ry1 - cy0, math.hypot(rx1 - cx0, ry1 - cy0), 1]
            if nige0[2] > nige1[2]:
                nige0, nige1 = nige1, nige0
            obs0 = np.array([1., 0., cx1 - cx0, cy1 - cy0, cdist] + nige0 + nige1)
            obs0_t = torch.tensor(obs0, dtype=torch.float32).unsqueeze(0)

            # 1番の方
            nige2 = [rx0 - cx1, ry0 - cy1, math.hypot(rx0 - cx1, ry0 - cy1), 1]
            nige3 = [0.,0.,1.,0.] if rid0 == rid1 else [rx1 - cx1, ry1 - cy1, math.hypot(rx1 - cx1, ry1 - cy1), 1]
            if nige2[2] > nige3[2]:
                nige2, nige3 = nige3, nige2
            obs1 = np.array([0., 1., cx0 - cx1, cy0 - cy1, cdist] + nige2 + nige3)
            obs1_t = torch.tensor(obs1, dtype=torch.float32).unsqueeze(0)
            with torch.no_grad():
                qval0_t = q_net(obs0_t).max(dim=1)
                qval1_t = q_net(obs1_t).max(dim=1)
            angle0 = qval0_t[1].item() * (2 * np.pi / 8) + np.random.uniform(-0.1,0.1)
            angle1 = qval1_t[1].item() * (2 * np.pi / 8) + np.random.uniform(-0.1,0.1)
            move(cid, cx0 + np.cos(angle0), cy0 + np.sin(angle0))
            move(cid + 1, cx1 + np.cos(angle1), cy1 + np.sin(angle1))

    # 3. 更新した内部データをセーブ
    save_data(memory)
