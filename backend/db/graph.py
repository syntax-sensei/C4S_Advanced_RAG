import sqlite3
import os
import networkx as nx
import matplotlib.pyplot as plt


def build_and_save_graph(db_path: str, out_path: str = None):
	if not os.path.exists(db_path):
		raise FileNotFoundError(f"Database file not found: {db_path}")

	if out_path is None:
		out_path = os.path.join(os.path.dirname(db_path), 'entities_graph.png')

	conn = sqlite3.connect(db_path)
	cursor = conn.cursor()

	# Read tables
	cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';")
	tables = [row[0] for row in cursor.fetchall()]

	# Collect foreign key relations
	edges = []  # (from_table, to_table, info)
	for t in tables:
		try:
			cursor.execute(f"PRAGMA foreign_key_list('{t}');")
			fks = cursor.fetchall()
		except sqlite3.OperationalError:
			fks = []
		for fk in fks:
			# PRAGMA foreign_key_list returns: id, seq, table, from, to, on_update, on_delete, match
			ref_table = fk[2]
			from_col = fk[3]
			to_col = fk[4]
			edges.append((t, ref_table, f"{from_col}->{to_col}"))

	conn.close()

	# Build graph
	G = nx.DiGraph()
	for t in tables:
		G.add_node(t)
	for src, dst, label in edges:
		G.add_edge(src, dst, label=label)

	# Draw graph
	plt.figure(figsize=(10, max(6, len(tables) * 0.5)))
	pos = nx.spring_layout(G, seed=42)
	nx.draw_networkx_nodes(G, pos, node_size=1200, node_color="#87CEFA")
	nx.draw_networkx_labels(G, pos)
	nx.draw_networkx_edges(G, pos, arrowstyle='->', arrowsize=20)

	# Edge labels
	edge_labels = {(u, v): d.get('label', '') for u, v, d in G.edges(data=True)}
	if edge_labels:
		nx.draw_networkx_edge_labels(G, pos, edge_labels=edge_labels, font_color='red')

	plt.title('Database Tables and Foreign Keys')
	plt.axis('off')
	plt.tight_layout()
	plt.savefig(out_path, dpi=200)
	plt.close()

	return out_path


if __name__ == '__main__':
	# assume script located in backend/db
	script_dir = os.path.dirname(__file__)
	db_file = os.path.join(script_dir, 'entities.db')
	# fallback to project root if not found
	if not os.path.exists(db_file):
		db_file = os.path.join(os.getcwd(), 'backend', 'db', 'entities.db')
	if not os.path.exists(db_file):
		db_file = os.path.join(os.getcwd(), 'backend', 'entities.db')

	out = build_and_save_graph(db_file)
	print(f'Graph image written to: {out}')