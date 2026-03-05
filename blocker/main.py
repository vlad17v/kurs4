from blocker import Blocker


def main():
    blocker = Blocker()

    try:
        blocker.process()
    except KeyboardInterrupt:
        print("Приложение остановлено")
    finally:
        blocker.state_manager.save_state()


if __name__ == "__main__":
    main()

