#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(0);
    cin.tie(0);
    // sudoku solver
    vector<vector<int>> a(9, vector<int>(9));
    for (int i = 0; i < 9; i++) {
        string t;
        cin >> t;
        for (int j = 0; j < 9; j++) {
            if (t[j] == '?') {
                a[i][j] = 0;
            } else {
                a[i][j] = t[j] - '0';
            }
        }
    }
    // maintain 9bit of each row, column and block
    vector<int> row(9), col(9), block(9);
    for (int i = 0; i < 9; i++) {
        for (int j = 0; j < 9; j++) {
            if (a[i][j] != 0) {
                row[i] |= (1 << a[i][j]);
                col[j] |= (1 << a[i][j]);
                block[(i / 3) * 3 + j / 3] |= (1 << a[i][j]);
            }
        }
    }
    vector<tuple<int, int, int>> empty;
    for (int i = 0; i < 9; i++) {
        for (int j = 0; j < 9; j++) {
            if (a[i][j] == 0) {
                int cnt = __builtin_popcount(row[i]) + __builtin_popcount(col[j]) + __builtin_popcount(block[(i / 3) * 3 + j / 3]);
                empty.push_back({cnt, i, j});
            }
        }
    }
    sort(empty.begin(), empty.end(), greater<>());
    int iter = 0;
    // solve sudoku by dfs
    function<int(int)> dfs = [&](int idx) {
        if (idx == empty.size()) {
            for (int i = 0; i < 9; i++) {
                for (int j = 0; j < 9; j++) {
                    cout << a[i][j];
                }
                cout << '\n';
            }
            return 1;
        }
        auto [cn, x, y] = empty[idx];
        int ret = 0;
        for (int i = 1; i <= 9; i++) {
            if ((row[x] & (1 << i)) == 0 && (col[y] & (1 << i)) == 0 && (block[(x / 3) * 3 + y / 3] & (1 << i)) == 0) {
                a[x][y] = i;
                row[x] |= (1 << i);
                col[y] |= (1 << i);
                block[(x / 3) * 3 + y / 3] |= (1 << i);
                ret += dfs(idx + 1);
                if (ret >= 1) {
                    return ret;
                }
                a[x][y] = 0;
                row[x] ^= (1 << i);
                col[y] ^= (1 << i);
                block[(x / 3) * 3 + y / 3] ^= (1 << i);
            }
        }
        return ret;
    };
    int ans = dfs(0);
    return 0;
}