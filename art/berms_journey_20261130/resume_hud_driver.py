"""Resume after the verified R14 checkpoint and applied/frozen HUD patch."""
from pathlib import Path

driver=Path(__file__).with_name('final_hud_driver.py')
code=driver.read_text()
prefix=code[:code.index("while not (EVIDENCE/'final-native-r14.json').exists():")]
tail=code[code.index("tests=unity('tests');"):]
bootstrap="""
assert json.loads((EVIDENCE/'r14-checkpoint.json').read_text())['passed']
source=json.loads((ART/'candidate-source.json').read_text())
assert source['revision']=='r15-shared-hud'
paths=[row['path'] for row in source['modifiedAndAddedInputs']]
verify_inputs(source)
"""
exec(compile(prefix+bootstrap+tail,str(driver),'exec'),{'__file__':str(driver)})
