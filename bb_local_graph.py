import argparse
from collections import Counter
import numpy as np
import networkx as nx
import matplotlib.pyplot as plt


def build_bb(n):
    l, m = (6, 6) if n == 72 else (12, 6)
    def shift(k):
        return np.roll(np.eye(k, dtype=np.uint8), -1, axis=0)
    x = np.kron(shift(l), np.eye(m, dtype=np.uint8))
    y = np.kron(np.eye(l, dtype=np.uint8), shift(m))
    A = (np.linalg.matrix_power(x, 3) + y + y @ y) % 2
    B = (np.linalg.matrix_power(y, 3) + x + x @ x) % 2
    H_X = np.hstack((A, B))
    H_Z = np.hstack((B.T, A.T))
    assert not np.any((H_X @ H_Z.T) % 2)
    for H in (H_X, H_Z):
        assert np.all(H.sum(axis=0) == 3)
        assert np.all(H.sum(axis=1) == 6)
    return H_X, H_Z


def make_graph(H_X, H_Z, channel='both'):
    G = nx.Graph()
    n = H_X.shape[1]
    G.add_nodes_from((('v', i) for i in range(n)))
    for kind, H in [('X', H_X), ('Z', H_Z)]:
        if channel not in ('both', kind):
            continue
        G.add_nodes_from((kind, i) for i in range(H.shape[0]))
        for c, v in zip(*np.nonzero(H)):
            G.add_edge((kind, int(c)), ('v', int(v)))
    return G


def show_local(H_X, H_Z, center=0, depth=2, channel='both', output=None, show=True):
    G = make_graph(H_X, H_Z, channel)
    root = ('v', center)
    if root not in G or depth < 1:
        raise ValueError('Invalid qubit index or depth')
    local = nx.ego_graph(G, root, radius=depth)
    distances = nx.single_source_shortest_path_length(local, root)
    # Shell layout preserves graph-distance layers, not hardware coordinates.
    shells = [sorted(v for v, d in distances.items() if d == k)
              for k in range(max(distances.values()) + 1)]
    pos = nx.shell_layout(local, nlist=shells)
    print('Center:', root, 'neighbors:', sorted(G.neighbors(root)))
    for kind in ('v', 'X', 'Z'):
        print(kind, 'full graph degree distribution:', dict(Counter(G.degree(v) for v in G if v[0] == kind)))
    print('Local nodes:', len(local), 'edges:', local.number_of_edges())
    # Count distinct simple 4-cycles containing the selected qubit.
    neighbors = sorted(G.neighbors(root))
    cycles = []
    for i, c1 in enumerate(neighbors):
        for c2 in neighbors[i+1:]:
            for v in sorted(set(G[c1]) & set(G[c2]) - {root}):
                cycles.append((root, c1, v, c2))
    print('4-cycles through center:', len(cycles))
    fig, ax = plt.subplots(figsize=(11, 10))
    nx.draw_networkx_edges(local, pos, ax=ax, alpha=.5)
    for kind, color, shape in [('v', '#8bbcf0', 'o'), ('X', '#67c6aa', 's'), ('Z', '#efb366', 's')]:
        nodes = [v for v in local if v[0] == kind and v != root]
        if nodes:
            nx.draw_networkx_nodes(local, pos, nodelist=nodes, node_color=color,
                                   node_shape=shape, node_size=650, ax=ax, label=kind)
    nx.draw_networkx_nodes(local, pos, nodelist=[root], node_color='#e85c5c',
                           node_size=950, ax=ax, label='center qubit')
    nx.draw_networkx_labels(local, pos, labels={v: f'{v[0]}{v[1]}' for v in local}, font_size=8, ax=ax)
    ax.set_title(f'BB n={H_X.shape[1]} | {channel} checks | center v{center} | radius {depth}')
    ax.legend(loc='upper right'); ax.axis('off'); fig.tight_layout()
    if output:
        fig.savefig(output, dpi=180, bbox_inches='tight')
    if show:
        plt.show()
    plt.close(fig)
    return local


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--n', type=int, choices=[72,144], default=144)
    p.add_argument('--center', type=int, default=0)
    p.add_argument('--depth', type=int, default=2)
    p.add_argument('--channel', choices=['X','Z','both'], default='both')
    p.add_argument('--output', default=None)
    p.add_argument('--no-show', action='store_true')
    a = p.parse_args()
    show_local(*build_bb(a.n), center=a.center, depth=a.depth, channel=a.channel, output=a.output, show=not a.no_show)
