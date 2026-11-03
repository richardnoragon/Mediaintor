"""Launch the immutable container application; all writable state is under HOME."""
import sys
sys.path.insert(0, '/opt/mediainator')
from mediainator.__main__ import main
raise SystemExit(main())
