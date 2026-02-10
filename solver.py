import time

class BranchAndBoundSolver:
    def __init__(self, data):
        self.employees = data['employees']
        self.shifts = [s for s in data['shift_types']] + ['-']
        self.data = data
        
        # Requests cache for O(1) access
        self.requests_map = {} 
        self._preprocess_requests()

        # Solver State
        self.best_solution = None
        self.best_cost = float('inf')
        self.nodes_visited = 0
        self.start_time = 0
        self.time_limit = 0
        self.history = [] # Stores (time, cost) tuples for plotting

    def _preprocess_requests(self):
        """Maps (Emp, Day) -> {Shift: Weight}."""
        # OFF requests
        for req in self.data.get('shift_off_requests', []):
            k = (req['employee'], req['day'])
            if k not in self.requests_map: self.requests_map[k] = {}
            self.requests_map[k][req['shift']] = req['weight']

        # ON requests (prefixed with ON_)
        for req in self.data.get('shift_on_requests', []):
            k = (req['employee'], req['day'])
            if k not in self.requests_map: self.requests_map[k] = {}
            self.requests_map[k][f"ON_{req['shift']}"] = req['weight']

    def evaluate(self, solution):
        """Generates a detailed quality report of the solution."""
        report = {"total_cost": 0, "violations_off": 0, "violations_on": 0, "total_weight": 0, "details": []}
        
        # Audit OFF Requests
        for req in self.data.get('shift_off_requests', []):
            report["total_weight"] += req['weight']
            assigned = solution.get((req['employee'], req['day']), '-')
            if assigned == req['shift']:
                report["total_cost"] += req['weight']
                report["violations_off"] += 1
                report["details"].append(f"[OFF] {req['employee']} D{req['day']}: Trabalhou {assigned} (Era folga)")

        # Audit ON Requests
        for req in self.data.get('shift_on_requests', []):
            report["total_weight"] += req['weight']
            assigned = solution.get((req['employee'], req['day']), '-')
            if assigned != req['shift']:
                report["total_cost"] += req['weight']
                report["violations_on"] += 1
                report["details"].append(f"[ON] {req['employee']} D{req['day']}: Fez {assigned} (Queria {req['shift']})")

        if report["total_weight"] > 0:
            report["satisfaction"] = 100 * (1 - (report["total_cost"] / report["total_weight"]))
        else:
            report["satisfaction"] = 100.0
            
        return report

    def solve(self, limit_days, time_limit=60):
        """Starts Branch & Bound search."""
        print(f"\n>>> Iniciando Otimização (Branch & Bound)")
        print(f"    Restrições: Demanda, CLT e Preferências.")
        
        self.time_limit = time_limit
        self.start_time = time.time()
        self.nodes_visited = 0
        self.best_solution = None
        self.best_cost = float('inf')
        self.history = [] 
        
        # Sort variables by day for effective Forward Checking
        variables = [(e, d) for d in range(limit_days) for e in self.employees]
        
        self._backtrack({}, variables, 0)
        
        elapsed = time.time() - self.start_time
        found = self.best_solution is not None
        
        return found, self.best_solution, elapsed, self.nodes_visited, self.best_cost, self.history

    def _calc_incremental_cost(self, emp, day, shift):
        """Calculates local soft penalty."""
        cost = 0
        reqs = self.requests_map.get((emp, day), {})
        
        # Penalty if working on a requested OFF day
        if shift in reqs and not shift.startswith('ON_'):
            cost += reqs[shift]
            
        # Penalty if NOT working on a requested ON shift
        for k, w in reqs.items():
            if k.startswith('ON_') and shift != k.replace('ON_', ''):
                cost += w
        return cost

    def _forward_check_demand(self, assignment, current_day):
        """Constraint Propagation: Checks if daily demand is still achievable."""
        reqs = self.data['cover_requirements'].get(current_day, {})
        if not reqs: return True

        counts = {s: 0 for s in self.shifts}
        assigned_emps = 0
        
        for e in self.employees:
            if (e, current_day) in assignment:
                counts[assignment[(e, current_day)]] += 1
                assigned_emps += 1
        
        remaining = len(self.employees) - assigned_emps
        
        for s, min_needed in reqs.items():
            if (min_needed - counts.get(s, 0)) > remaining:
                return False # Prune: Impossible to meet demand
        return True

    def _check_hard_constraints(self, assignment, emp, day, shift):
        """Checks CLT Hard Constraints."""
        # 1. Min Rest (11h): No Day shift after Night shift
        if day > 0:
            prev = assignment.get((emp, day-1), '-')
            if prev.startswith('n') and shift != '-' and not shift.startswith('n'):
                return False

        # 2. Max 6 consecutive work days
        if shift != '-' and day >= 6:
            worked_last_6 = True
            for k in range(1, 7):
                if assignment.get((emp, day-k), '-') == '-':
                    worked_last_6 = False; break
            if worked_last_6: return False
        return True

    def _backtrack(self, assignment, variables, index, current_cost=0):
        # Time & Bound Pruning
        if self.nodes_visited % 2000 == 0:
            if time.time() - self.start_time > self.time_limit: return
        
        if current_cost >= self.best_cost: return

        # Base Case: Solution Found
        if index == len(variables):
            self.best_solution = assignment.copy()
            self.best_cost = current_cost
            elapsed = time.time() - self.start_time
            self.history.append((elapsed, current_cost))
            print(f"    -> Nova melhor solução: Custo {self.best_cost}")
            return

        emp, day = variables[index]
        self.nodes_visited += 1

        # Global Forward Checking validation when moving to a new day
        if index > 0 and day > variables[index-1][1]:
            prev_day = variables[index-1][1]
            reqs = self.data['cover_requirements'].get(prev_day, {})
            counts = {s: 0 for s in self.shifts}
            for e_chk in self.employees: counts[assignment[(e_chk, prev_day)]] += 1
            for s, m in reqs.items():
                if counts.get(s, 0) < m: return # Demand failed

        # Heuristic Order: Work shifts first to meet demand
        shifts_ordered = [s for s in self.shifts if s != '-'] + ['-']

        for shift in shifts_ordered:
            if self._check_hard_constraints(assignment, emp, day, shift):
                assignment[(emp, day)] = shift
                
                # Arc Consistency (Forward Checking)
                if self._forward_check_demand(assignment, day):
                    new_cost = current_cost + self._calc_incremental_cost(emp, day, shift)
                    self._backtrack(assignment, variables, index + 1, new_cost)
                    
                    if time.time() - self.start_time > self.time_limit:
                        del assignment[(emp, day)]; return

                del assignment[(emp, day)]