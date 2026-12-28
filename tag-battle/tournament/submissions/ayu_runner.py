import math
from engine import move, save_data, load_data, get_config
import numpy as np

def commander(chasers: dict, runners: dict, turn: int):
    """
    毎ターン呼び出される司令官関数。

    Args:
        chasers: {鬼ID: (x, y), ...} 全ての鬼の位置
        runners: {逃走者ID: (x, y), ...} 生存している逃走者の位置
        turn: 現在のターン数 (0, 1, 2, ...)
    """
    def rotate_matrix(angle: float) -> tuple[float, float, float, float]:
        return np.array([
            [np.cos(angle), -np.sin(angle)],
            [np.sin(angle), np.cos(angle)],
        ])
    config = get_config()

    if not chasers:
        return

    # 1. 前ターンの記憶データをロード（初回ターンは None が返るため初期値を設定）
    memory = load_data()
    if memory is None:
        # まっすぐ逃げるかどうか
        # 遠い方から逃げにする

        memory = {}
        dists = []
        for rid, (rx, ry) in runners.items():
            dist = min([math.hypot(rx - cx, ry - cy) for cx, cy in chasers.values()])
            dists.append((dists,rid))
        dists.sort()
        memory[dists[-1][1]] = 1
        memory[dists[-2][1]] = 1
        memory[dists[-3][1]] = 1

    corner = np.array([
        [0.,0.],[0.,1.],[1.,0.],[1.,1.]
    ])

    for rid, (rx, ry) in runners.items():
        pos = np.array([rx,ry])
        # current_min_dist = min([np.linalg.norm(pos - corner[i]) for i in range(4)])
        if len(runners) > 3 and (rid in memory.keys()):
            num_cands = 10
            cands = [np.clip(np.array([0.02,0])@rotate_matrix(2.0*np.pi*i/num_cands) + pos, 0, 1) for i in range(num_cands)]
            cands.append(pos)
            cands.append(np.array([0.02,0])+pos)
            cands.append(np.array([-0.02,0])+pos)
            cands.append(np.array([0,0.02])+pos)
            cands.append(np.array([0,-0.02])+pos)
        else:
            cands = [pos]
            vec = pos - np.array([0.5,0.5])
            vecdist = np.linalg.norm(vec)
            cand = vec@rotate_matrix(0.02/vecdist) + np.array([0.5,0.5])
            cands.append(np.clip(cand, 0., 1.))
            cand = vec@rotate_matrix(-0.02/vecdist) + np.array([0.5,0.5])
            cands.append(np.clip(cand, 0., 1.))

            if vec[0] < -0.2:
                cands.append(pos + np.array([0.02,0]))
            elif vec[0] > 0.2:
                cands.append(pos + np.array([-0.02,0]))
            if vec[1] < -0.2:
                cands.append(pos + np.array([0,0.02]))
            elif vec[1] > 0.2:
                cands.append(pos + np.array([0,-0.02]))
        nearests = []
        for cand in cands:
            tx = cand[0]
            ty = cand[1]
            min_dist = min([math.hypot(tx - cx, ty - cy) for cx, cy in chasers.values()] + [math.hypot(tx - c[0], ty - c[1]) for c in corner])
            nearests.append(min_dist)
        max_near = max(nearests)
        min_near = min(nearests)
        if max_near < 0.04:
            num_cands = 10
            cands += [np.clip(np.array([0.02,0])@rotate_matrix(2.0*np.pi*i/num_cands) + pos, 0, 1) for i in range(num_cands)]
            nearests = []
            for cand in cands:
                tx = cand[0]
                ty = cand[1]
                min_dist = min([math.hypot(tx - cx, ty - cy) for cx, cy in chasers.values()] + [math.hypot(tx - c[0], ty - c[1]) for c in corner])
                nearests.append(min_dist)
        # target_pos = cands[nearests.index(max(nearests))]
        
        # 距離が0.16以上なら確率的に変な動き
        if min_near < 0.16:
            target_pos = cands[nearests.index(max(nearests))]
        elif np.random.uniform() < (min_near - 0.1) * 3:
            target_pos = cands[nearests.index(max(nearests))]
        else:
            target_pos = cands[np.random.randint(0,len(cands))]

        move(rid, target_pos[0], target_pos[1])

    # 3. 更新した記憶データをセーブ（次のターンに load_data() で取り出せます）
    save_data(memory)
