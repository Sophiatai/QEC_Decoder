"""Educational BB code constructor. pip install numpy matplotlib
Run: python bb_code_visualizer.py --code 1 (or 2, 3) [--no-show]
All matrices use GF(2); indices are zero-based.
"""
import argparse # 用來讀取命令列參數
from pathlib import Path # 匯入 Path，負責建立、組合及操作檔案路徑
from itertools import combinations # 匯入 combinations，用來窮舉所有可能的量子位元組合，以檢查碼距
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap # 讓矩陣圖可以使用指定的兩種顏色
from matplotlib.collections import LineCollection # 用來一次繪製 Tanner graph 中大量的連線

# Monomials are (power of x, power of y). Only curated presets are exposed.
# 設定三種BB code選單的各個參數，分別為(l,m,A的x、y次方數,B的x、y次方數,n、k、d)
PRESETS = {
    '1': (6, 3, [(0,0),(2,1),(5,0)], [(0,0),(1,2),(0,2)], (36,4,4)),
    '2': (6, 6, [(3,0),(0,1),(0,2)], [(0,3),(1,0),(2,0)], (72,12,6)),
    '3': (12,6, [(3,0),(0,1),(0,2)], [(0,3),(1,0),(2,0)], (144,12,12)),
}

def rref(H): # 計算輸入矩陣在 GF(2) 下的列最簡形式及 pivot 欄位，即Gaussian Elimination
    R=np.array(H,dtype=np.uint8,copy=True)%2 # 將矩陣複製為 uint8 整數陣列，再對每個元素模 2，確保元素只可能是 0 或 1
    piv=[] # 建立空串列 piv，用來記錄 pivot 欄位
    for c in range(R.shape[1]): # 依序處理矩陣中的每一欄
        r=len(piv)
        if r==R.shape[0]: break # pivot最多有rank個
        ids=np.flatnonzero(R[r:,c]) # 在第 r 列以下尋找目前欄中所有值為 1 的位置
        if not ids.size: continue # 若目前欄在剩餘列中沒有任何 1，表示此欄不是 pivot，直接處於下一欄
        j=r+ids[0]
        R[[r,j]]=R[[j,r]] # 交換第j列與第r列，等效於temp = R[r].copy()，R[r] = R[j]，R[j] = temp
        ids=np.flatnonzero(R[:,c])
        ids=ids[ids!=r]
        R[ids]^=R[r] # 消去該欄除了第r欄之外的非零元素
        piv.append(c)
    return R,piv

def rank(H): return len(rref(H)[1]) # 定義矩陣的 rank，結果等於 RREF 中找到的 pivot 數量

def nullspace(H):
    R,piv=rref(H); n=H.shape[1]
    free=[j for j in range(n) if j not in piv] # 找出所有不是 pivot 的自由變數欄位
    N=np.zeros((len(free),n),dtype=np.uint8)
    for i,j in enumerate(free):
        N[i,j]=1; N[i,piv]=R[:len(piv),j]
    return N

def logical_basis(H_check,H_stab):
    R,piv=rref(H_stab)
    basis=R[:len(piv)] # Stabilizer 基底 + 已找到的 logical operators 所張成空間的基底
    ops=[] # 只儲存選出的 logical operators
    for v in nullspace(H_check):
        T,p=rref(np.vstack([basis,v]))
        if len(p)>len(basis):
            ops.append(v.copy())
            basis=T[:len(p)]
    return np.asarray(ops,dtype=np.uint8).reshape(-1,H_check.shape[1]) # np.asarray() 將 list 轉換成 NumPy array，dtype=np.uint8 指定資料型態

def inverse(P):
    I=np.eye(len(P),dtype=np.uint8) # 建立與 P 相同大小的單位矩陣 I
    R,_=rref(np.hstack([P,I])) # 將 [P | I] 合併成增廣矩陣並進行 RREF
    if not np.array_equal(R[:,:len(P)],I): raise ValueError('Singular pairing') # 檢查左半邊矩陣是否等於I
    return R[:,len(P):] # 回傳增廣矩陣右半邊，即P的inverse

def circulant(n): return np.roll(np.eye(n,dtype=np.uint8),1,axis=1) # 循環位移

def polynomial(x,y,terms): # 把多項式項目轉成 0/1 矩陣
    out=np.zeros_like(x) # 建立與輸入矩陣相同形狀的全 0 輸出矩陣
    for a,b in terms:
        out ^= (np.linalg.matrix_power(x,a) @ np.linalg.matrix_power(y,b)) % 2
    return out

class BBCodeStructure:
    def __init__(self, choice='1'): # # 定義建構函式，預設選擇碼組 1
        if choice not in PRESETS: raise ValueError('Choose a curated preset: 1, 2, 3') # 若輸入不是 1、2、3，拋出明確的例外
        self.ell,self.m,at,bt,self.parameters=PRESETS[choice] # 從PRESETS讀出預期參數
        self.S_l=circulant(self.ell); self.S_m=circulant(self.m) # 建立大小為l x l、m x m的循環矩陣
        self.x=np.kron(self.S_l,np.eye(self.m,dtype=np.uint8))
        self.y=np.kron(np.eye(self.ell,dtype=np.uint8),self.S_m)
        self.A=polynomial(self.x,self.y,at); self.B=polynomial(self.x,self.y,bt)
        self.H_X=np.hstack([self.A,self.B]); self.H_Z=np.hstack([self.B.T,self.A.T])
        self.n_qubits=self.H_X.shape[1]
        self.n_x_checks,self.n_z_checks=len(self.H_X),len(self.H_Z)
        self.rank_x,self.rank_z=rank(self.H_X),rank(self.H_Z)
        self.n_logical=self.n_qubits-self.rank_x-self.rank_z
        self.L_X=logical_basis(self.H_Z,self.H_X); self.L_Z=logical_basis(self.H_X,self.H_Z)
        self.P_before=self.L_X @ self.L_Z.T % 2 # 計算初始邏輯配對矩陣
        self.L_X=inverse(self.P_before) @ self.L_X % 2
        self.P_after=self.L_X @ self.L_Z.T % 2
        self.validate()
    def validate(self):
        n,k,_=self.parameters
        # assert 是 Python 中的斷言（Assertion），主要用來檢查程式執行時是否符合預期的條件。如果條件成立，程式會繼續執行；如果條件不成立，程式就會拋出 AssertionError
        assert (self.n_qubits,self.n_logical)==(n,k)
        assert np.array_equal(self.x@self.y,self.y@self.x) # 檢查x、y是否對易
        assert not (self.H_X@self.H_Z.T%2).any() # 檢查H_x、H_y是否正交
        assert not (self.H_Z@self.L_X.T%2).any()
        assert not (self.H_X@self.L_Z.T%2).any()
        assert self.L_X.shape==self.L_Z.shape==(k,n)
        assert np.array_equal(self.P_after,np.eye(k,dtype=np.uint8))
        for H in (self.H_X,self.H_Z):
            assert np.all(H.sum(axis=1)==6) and np.all(H.sum(axis=0)==3) # 檢查是否每個 row 恰好有 6 個 1、每個 column 恰好有 3 個 1
    def verify_small_distance(self): # 定義只適用於 36-qubit 預設碼的碼距驗證函式
        if self.n_qubits!=36: raise ValueError('Only the small preset is exhaustively checked')
        for H,L in ((self.H_X,self.L_X),(self.H_Z,self.L_Z)):
            found=None # 設定目前尚未找到違反條件的錯誤為none
            for w in range(1,5):
                for ids in combinations(range(self.n_qubits),w): # 窮舉從所有量子位元中選取指定數量的位元組合
                    if not (H[:,ids].sum(axis=1)%2).any() and (L[:,ids].sum(axis=1)%2).any():
                        found=w; break
                if found: break
            assert found==4, found # if found != 4:，raise AssertionError(found)

def matrix(ax,M,title):
    # 0 顯示淺灰色，1 顯示藍色，不做插值，以每個矩陣元素為一個方格顯示
    ax.imshow(M,cmap=ListedColormap(['#f4f5f7','#2459a6']),vmin=0,vmax=1,interpolation='nearest',aspect='equal') # 使用 imshow 顯示矩陣
    ax.set_title(f'{title}  ({M.shape[0]} x {M.shape[1]})'); ax.set_xlabel('Column'); ax.set_ylabel('Row')
    if max(M.shape)<=18:
        ax.set_xticks(range(M.shape[1])); ax.set_yticks(range(M.shape[0])); ax.tick_params(labelsize=7)
        for i,j in np.ndindex(M.shape): ax.text(j,i,str(M[i,j]),ha='center',va='center',fontsize=7,color='white' if M[i,j] else '#555555')
    if M.shape[1]==2*M.shape[0] and title in ('H_X','H_Z'): ax.axvline(M.shape[0]-.5,color='#e19b35',lw=1.5)

def visualize(code,out,show=True):
    out=Path(out); out.mkdir(parents=True,exist_ok=True)
    def emit(fig,name):
        fig.tight_layout(); path=out/(name+'.png'); fig.savefig(path,dpi=170,bbox_inches='tight'); print(path)
        if show: plt.show()
        plt.close(fig)
    for i,(title,pairs) in enumerate([
        ('Circulant permutations',[('S_l',code.S_l),('S_m',code.S_m)]),
        ('Kronecker products',[('x',code.x),('y',code.y)]),
        ('Polynomial matrices',[('A',code.A),('B',code.B)]),
        ('CSS check matrices',[('H_X',code.H_X),('H_Z',code.H_Z)]),
        ('Logical bases',[('L_X',code.L_X),('L_Z',code.L_Z)]),
        ('Canonical pairing',[('Before',code.P_before),('After',code.P_after)])],1):
        fig,axes=plt.subplots(1,2,figsize=(12,5)); fig.suptitle(f'Step {i}: {title}')
        for ax,(name,M) in zip(axes,pairs): matrix(ax,M,name)
        emit(fig,f'{i:02d}_{title.lower().replace(" ","_")}')
    # Exact Tanner graph: separate panels to avoid mixing Pauli check types.
    fig,axes=plt.subplots(2,1,figsize=(15,9)); fig.suptitle(f'Final BB code {code.parameters}: Tanner graphs (not hardware layout)')
    for ax,H,color,label in zip(axes,(code.H_X,code.H_Z),('#2459a6','#b84646'),('X','Z')):
        n=H.shape[1]; h=H.shape[0]; q=np.linspace(0,1,n); c=np.linspace(0,1,h)
        seg=[[(q[j],0),(c[i],1)] for i,j in zip(*np.nonzero(H))]
        ax.add_collection(LineCollection(seg,colors=color,linewidths=.55,alpha=.20))
        ax.scatter(q[:n//2],np.zeros(n//2),s=13,color='#2459a6',label='Left data'); ax.scatter(q[n//2:],np.zeros(n//2),s=13,color='#168675',label='Right data')
        ax.scatter(c,np.ones(h),s=19,marker='s',color=color,label=label+' checks')
        ax.set(xlim=(-.03,1.03),ylim=(-.15,1.18),title=f'{label}: {h} checks, {n} data nodes, {int(H.sum())} edges'); ax.axis('off'); ax.legend(loc='upper center',ncol=3,fontsize=8)
        if n<=36:
            for j,v in enumerate(q): ax.text(v,-.045,str(j),ha='center',va='top',fontsize=6)
            for i,v in enumerate(c): ax.text(v,1.04,str(i),ha='center',fontsize=6)
    emit(fig,'07_final_tanner_graph')
    np.savez_compressed(out/'matrices.npz',H_X=code.H_X,H_Z=code.H_Z,L_X=code.L_X,L_Z=code.L_Z)

if __name__=='__main__':
    # 建立參數解析器，支援 --code、--no-show及 --out
    parser=argparse.ArgumentParser()
    parser.add_argument('--code',choices=PRESETS) # choices=PRESETS 代表允許的值是 PRESETS 字典中的鍵
    # 下指令方法: python bb_code_visualizer.py --code 2
    parser.add_argument('--no-show',action='store_true')
    parser.add_argument('--out',type=Path)
    args=parser.parse_args()
    choice=args.code
    if choice is None: # 若未透過參數指定碼組，則進入互動式選擇流程
        for key,p in PRESETS.items(): print(key, 'BB',p[-1], 'l,m=',p[:2]) # 列出三種碼組
        choice=input('Select code (1/2/3): ').strip() # 由使用者輸入 1、2 或 3，並去除兩端空白
    code=BBCodeStructure(choice) # 建立所選 BB 碼物件
    print('n,k,d (preset):',code.parameters,'ranks:',code.rank_x,code.rank_z)
    if choice=='1': code.verify_small_distance(); print('Small-code distance verified by exhaustive search through weight 4.')
    print('CSS / logical pairing / degree checks passed.')
    # 呼叫繪圖函式。若未指定輸出路徑，則預設輸出到目前腳本所在目錄下的 bb_results_<qubits>
    visualize(code,args.out or Path(__file__).resolve().parent/f'bb_results_{code.n_qubits}',not args.no_show)
