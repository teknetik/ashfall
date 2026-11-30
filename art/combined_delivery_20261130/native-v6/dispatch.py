"""Keep the service main process waiting outside its owned native scope."""
import subprocess,sys
raise SystemExit(subprocess.run(sys.argv[1:]).returncode)
