"""Внутренняя очередь заявок: запускать только на компьютере владельца базы."""
import argparse
from pathlib import Path
from bot import PACKAGES, SLOTS, STATUSES, Studio

def main(argv=None):
    p=argparse.ArgumentParser(description='Просмотр заявок без вывода контактов')
    p.add_argument('--db',type=Path,required=True,help='Существующая база бота')
    sub=p.add_subparsers(dest='operation',required=True)
    sub.add_parser('list',help='Показать заявки')
    change=sub.add_parser('set-status',help='Изменить статус одной заявки')
    change.add_argument('ref')
    change.add_argument('status',choices=('contacted','confirmed'))
    args=p.parse_args(argv)
    if not args.db.is_file():
        p.error('База не найдена')
    studio=Studio(str(args.db))
    try:
        if args.operation=='list':
            for ref, package, slot, status in studio.operator_queue():
                print(f'{ref} | {PACKAGES[package]} | {SLOTS[slot]} | {STATUSES[status]}')
            return 0
        if not studio.operator_set_status(args.ref.upper(),args.status):
            p.exit(2,'Заявка не найдена или переход не разрешён.\n')
        print(f'{args.ref.upper()}: {STATUSES[args.status]}')
        return 0
    finally:
        studio.db.close()

if __name__=='__main__':
    raise SystemExit(main())
