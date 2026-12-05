
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path

# ==========================================
# 1. 基本設定
# ==========================================
l = 3
I = np.eye(l, dtype=int)

# 建立向右循環移動的置換矩陣
S3 = np.roll(I, shift=1, axis=1)

# 建立輸出資料夾
output_dir = Path("S3_matrices")
output_dir.mkdir(exist_ok=True)

# 預先計算 S6 的所有次方
powers = {
    k: np.linalg.matrix_power(S3, k)
    for k in range(l + 1)
}


# ==========================================
# 2. 共用矩陣繪製函式
# ==========================================

def draw_matrix(ax, matrix, x=0, y=0):
    n = matrix.shape[0]

    # 繪製矩陣內的每個元素
    for row in range(n):
        for col in range(n):

            value = matrix[row, col]

            ax.text(
                x + col + 0.5,
                y + row + 0.5,
                str(value),
                ha="center",
                va="center",
                fontsize=20,
                color="royalblue" if value == 1 else "black",
                fontweight="bold" if value == 1 else "normal"
            )

    # 左括號
    ax.plot(
        [x + 0.1, x - 0.1, x - 0.1, x + 0.1],
        [y, y, y + n, y + n],
        color="black",
        linewidth=2
    )

    # 右括號
    ax.plot(
        [x + n - 0.1, x + n + 0.1,
         x + n + 0.1, x + n - 0.1],
        [y, y, y + n, y + n],
        color="black",
        linewidth=2
    )


# ==========================================
# 3. 繪製單一循環矩陣
# ==========================================

def plot_single_matrix(k):

    fig, ax = plt.subplots(figsize=(6, 4.5))

    ax.set_xlim(-2.5, l + 0.5)
    ax.set_ylim(l + 0.5, -0.5)
    ax.set_aspect("equal")
    ax.axis("off")

    # 顯示 S_l^k =
    ax.text(
        -1.3, l / 2,
        rf"$S_{{{l}}}^{{{k}}}=$",
        fontsize=26,
        ha="center",
        va="center"
    )

    # 呼叫共用矩陣繪製函式
    draw_matrix(ax, powers[k])

    fig.savefig(
        output_dir / f"S{l}_power_{k}.png",
        dpi=300,
        bbox_inches="tight",
        facecolor="white"
    )


# ==========================================
# 4. 繪製矩陣相乘過程
# ==========================================

def plot_multiplication(k):

    # 取出三個矩陣
    A = powers[k]
    B = powers[1]
    C = (A @ B) % 2

    # 驗證矩陣乘法結果
    assert np.array_equal(C, powers[k + 1])

    fig, ax = plt.subplots(figsize=(15, 5))

    # 三個矩陣的水平起始位置
    gap = 2
    x1 = 0
    x2 = l + gap
    x3 = 2 * (l + gap)

    ax.set_xlim(-0.5, x3 + l + 0.5)
    ax.set_ylim(l + 0.5, -2.5)
    ax.set_aspect("equal")
    ax.axis("off")

    # --------------------------------------
    # 繪製三個矩陣
    # --------------------------------------

    draw_matrix(ax, A, x=x1)
    draw_matrix(ax, B, x=x2)
    draw_matrix(ax, C, x=x3)

    # --------------------------------------
    # 在矩陣上方顯示次方標示
    # --------------------------------------

    ax.text(
        x1 + l / 2, -0.6,
        rf"$S_{{{l}}}^{{{k}}}$",
        fontsize=26,
        ha="center",
        va="center"
    )

    ax.text(
        x2 + l / 2, -0.6,
        rf"$S_{{{l}}}^1$",
        fontsize=26,
        ha="center",
        va="center"
    )

    ax.text(
        x3 + l / 2, -0.6,
        rf"$S_{{{l}}}^{{{k + 1}}}$",
        fontsize=26,
        ha="center",
        va="center"
    )

    # --------------------------------------
    # 在矩陣之間加入乘號及等號
    # --------------------------------------

    ax.text(
        x1 + l + gap / 2,
        l / 2,
        r"$\times$",
        fontsize=30,
        ha="center",
        va="center"
    )

    ax.text(
        x2 + l + gap / 2,
        l / 2,
        r"$=$",
        fontsize=30,
        ha="center",
        va="center"
    )

    # --------------------------------------
    # 圖片最上方顯示完整算式
    # --------------------------------------

    title = (
        rf"$S_{{{l}}}^{{{k}}}"
        rf"\times S_{{{l}}}^1"
        rf"=S_{{{l}}}^{{{k + 1}}}$"
    )

    # 最後一次相乘額外標示單位矩陣
    if k + 1 == l:
        title = title[:-1] + rf"=I_{{{l}}}$"

    ax.text(
        (x3 + l) / 2,
        -1.8,
        title,
        fontsize=28,
        ha="center",
        va="center"
    )

    # 儲存圖片
    fig.savefig(
        output_dir / f"S{l}_power_{k}_times_1.png",
        dpi=300,
        bbox_inches="tight",
        facecolor="white"
    )


# ==========================================
# 5. 產生單一矩陣圖片
# ==========================================

for k in range(1, l + 1):

    print(f"S{l}^{k} =")
    print(powers[k])
    print()

    plot_single_matrix(k)


# ==========================================
# 6. 產生矩陣相乘圖片
# ==========================================

for k in range(1, l):

    print(f"S{l}^{k} x S{l}^1 = S{l}^{k + 1}")

    plot_multiplication(k)


# ==========================================
# 7. 驗證循環週期
# ==========================================

assert np.array_equal(powers[l], I)

print(f"\nVerification passed: S{l}^{l} = I{l}")
print(f"Output directory: {output_dir.resolve()}")

# 顯示所有圖片
plt.show()
