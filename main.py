import os
import data_instance
import solver 
import visualization 

def main():
    FOLDER = "instances"

    # --- 1. File Selection ---
    if not os.path.exists(FOLDER):
        print(f"Crie a pasta '{FOLDER}' e adicione os arquivos .ros.")
        return

    files = [f for f in os.listdir(FOLDER) if f.endswith('.ros')]
    files.sort()
    
    if not files:
        print("Nenhum arquivo encontrado.")
        return

    print("\n=== NURSE ROSTERING OPTIMIZER ===")
    for i, f in enumerate(files):
        print(f" [{i+1}] {f}")
    
    try:
        selection = int(input("\nSelecione o arquivo: ")) - 1
        filename = files[selection]
    except: return

    # --- 2. Configuration ---
    try:
        limit_days = int(input("Número de dias: "))
        timeout = int(input("Tempo limite (s): "))
    except: limit_days, timeout = 5, 30

    # --- 3. Parsing ---
    file_path = os.path.join(FOLDER, filename)
    print(f"\nCarregando: {filename}...")
    try:
        data = data_instance.load_instance(file_path)
        print(f"Dados: {len(data['employees'])} funcionários carregados.")
    except Exception as e:
        print(f"Erro de leitura: {e}"); return

    # --- 4. Solving ---
    optimizer = solver.BranchAndBoundSolver(data)
    
    # Unpacking return values
    found, solution, elapsed, nodes, cost, history = optimizer.solve(limit_days, timeout)

    # --- 5. Reporting ---
    print("\n" + "="*60)
    print("RESULTADOS DA OTIMIZAÇÃO")
    print("="*60)
    
    if found:
        metrics = optimizer.evaluate(solution)
        
        print(f"STATUS:           SOLUÇÃO ENCONTRADA")
        print(f"Tempo Total:      {elapsed:.4f}s")
        print(f"Espaço de Busca:  {nodes} nós visitados")
        print("-" * 60)
        print(f"CUSTO FINAL:      {metrics['total_cost']}")
        print(f"SATISFAÇÃO:       {metrics['satisfaction']:.2f}%")
        print("-" * 60)
        print(f"Conflitos (Folga): {metrics['violations_off']}")
        print(f"Conflitos (Turno): {metrics['violations_on']}")
        
        try:
            visualization.save_schedule_image(solution, data['employees'], limit_days, data['shift_types'])
            visualization.plot_performance(history)
        except Exception as e:
            print(f"Aviso: Não foi possível gerar gráficos ({e})")
            
    else:
        print("STATUS: FALHA (Tempo esgotado sem solução viável)")
        print(f"Tempo: {elapsed:.4f}s | Nós: {nodes}")

if __name__ == "__main__":
    main()