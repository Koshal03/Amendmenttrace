from amendmenttrace.benchmark.bench import generate, rules_agent, naive_agent, grade

def test_48_unique_tasks():
    tasks, _ = generate()
    assert len({t["task_id"] for t in tasks}) == 48

def test_reference_solver_matches_key():
    for t, g in zip(*generate()):
        assert grade(rules_agent(t), g)["end_to_end"], t["task_id"]

def test_naive_fails_some():
    assert not all(grade(naive_agent(t), g)["end_to_end"] for t, g in zip(*generate()))
