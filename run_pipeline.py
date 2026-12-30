from setup_db import main as setup_db_main
from load_universe import main as load_universe_main
from load_prices import main as load_prices_main
from build_silver import main as build_silver_main
from build_gold import main as build_gold_main
from send_alerts import main as send_alerts_main


PIPELINE_FUNCTIONS = [
    (setup_db_main, 'setup_db'),
    (load_universe_main, 'load_universe'),
    (load_prices_main, 'load_prices'),
    (build_silver_main, 'build_silver'),
    (build_gold_main, 'build_gold'),
    (send_alerts_main, 'send_alerts')
]

def main():
    for function, name in PIPELINE_FUNCTIONS:
        try:
            print(f"Running step: '{name}'")
            function()
        except Exception as e:
            e.add_note(f"Execution failed during step {name}")
            raise


if __name__ == '__main__':
    main()