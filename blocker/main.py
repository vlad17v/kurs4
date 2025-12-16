from bittorrent_blocker import BittorrentBlocker


def main():
    blocker = BittorrentBlocker()

    try:
        blocker.process()
    except KeyboardInterrupt:
        print("Приложение остановлено")
    finally:
        blocker.state_manager.save_state()


if __name__ == "__main__":
    main()

