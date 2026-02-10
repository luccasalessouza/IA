import matplotlib
matplotlib.use('Agg') # Backend safe for non-GUI environments
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import random

def save_schedule_image(solution, employees, days_count, shifts):
    """Generates the main schedule grid visualization."""
    print(">>> Gerando imagem da escala (escala_visual.png)...")
    
    # Color mapping
    colors = {'E': '#ff9999', 'L': '#66b3ff', 'D': '#99ff99', 'N': '#c2c2f0', '-': '#f0f0f0'}
    for s in shifts:
        if s not in colors:
            colors[s] = "#" + "".join([random.choice('89ABCDEF') for _ in range(6)])

    fig, ax = plt.subplots(figsize=(max(10, days_count*0.6), max(4, len(employees)*0.5)))
    
    for i, emp in enumerate(employees):
        y = len(employees) - 1 - i
        for d in range(days_count):
            s = solution.get((emp, d), '-')
            # Draw cell
            ax.add_patch(patches.Rectangle((d, y), 1, 1, facecolor=colors.get(s, '#fff'), edgecolor='white'))
            # Draw text
            text_col = 'black' if s != '-' else '#ccc'
            ax.text(d+0.5, y+0.5, s, ha='center', va='center', fontsize=8, color=text_col)

    # Axis setup
    ax.set_xlim(0, days_count); ax.set_ylim(0, len(employees))
    ax.set_xticks([x+0.5 for x in range(days_count)])
    ax.set_xticklabels(range(1, days_count+1))
    ax.set_yticks([y+0.5 for y in range(len(employees))])
    ax.set_yticklabels(employees[::-1])
    ax.set_xlabel("Dias"); ax.set_title("Escala de Trabalho")
    
    plt.savefig("escala_visual.png", bbox_inches='tight', dpi=150)
    plt.close()
    print("Imagem salva!")

def plot_performance(history):
    """Generates a convergence graph (Cost vs Time)."""
    if not history: return

    print(">>> Gerando gráfico de convergência (performance_graph.png)...")
    times = [h[0] for h in history]
    costs = [h[1] for h in history]
    
    plt.figure(figsize=(10, 6))
    plt.plot(times, costs, marker='o', linestyle='-', color='b', label='Melhor Custo')
    plt.xlabel('Tempo (s)')
    plt.ylabel('Custo (Penalidade)')
    plt.title('Convergência: Branch & Bound')
    plt.grid(True)
    plt.legend()
    
    plt.savefig("performance_graph.png", dpi=150)
    plt.close()
    print("Gráfico salvo!")