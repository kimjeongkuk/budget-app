"""python -m budget_app 으로 실행할 때 가장 먼저 실행되는 파일."""

import sys

from budget_app.cli import main

# main()이 돌려준 숫자를 종료 코드로 사용한다 (0=정상, 그 외=오류)
sys.exit(main())