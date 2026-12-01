"""Complete the same R16 source through Unity's full data build, then full tests."""
from pathlib import Path

driver=Path(__file__).with_name('final_code_hud_driver.py')
code=driver.read_text()
code=code.replace("os.environ['ATHEN_JOURNEY_SCRIPTS_ONLY']='1'", "os.environ.pop('ATHEN_JOURNEY_SCRIPTS_ONLY',None);os.environ['ATHEN_JOURNEY_LOW_RESIDENT']='1'")
code=code.replace("os.environ.pop('ATHEN_JOURNEY_SCRIPTS_ONLY');verify_inputs(source)", "os.environ.pop('ATHEN_JOURNEY_LOW_RESIDENT');verify_inputs(source)")
code=code.replace("assert result['scriptsOnly'] and result['result']=='Succeeded' and result['errors']==0", "assert result['result']=='Succeeded' and result['errors']==0")
code=code.replace("Unity BuildOptions.Development | BuildOptions.BuildScriptsOnly on complete verified R14", "Proper Unity Development full-data build;17GiB resident/5GiBswap bounded scope")
exec(compile(code,str(driver),'exec'),{'__file__':str(driver)})
