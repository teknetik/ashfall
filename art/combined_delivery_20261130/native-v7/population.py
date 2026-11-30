"""Observe the ordinary population throughout the same real driving session."""
import json
import os
import time


def observe(qa, suite):
    start = None
    original_finish = suite.finish
    original_command = qa.cmd

    def sample(name):
        original_command("populationSnapshot",timeout=25)
        census=qa.read("population.json")
        row={"hostMonotonic":time.monotonic(),"frame":qa.snap()["frame"],"census":census}
        path=suite.OUT/(name+".json")
        path.write_text(json.dumps(row,indent=2)+"\n")
        return row

    def counts(c):
        return (c["actual"],c["target"],c["authored"],c["activeAuthored"],
                len(c["residents"]),len({p["root"] for p in c["people"]}))

    def done(c):
        return (counts(c)==(50,50,29,29,29,50) and sum(r["Travelled"]>5 for r in c["residents"])>=29*.8
                and len(c["children"])==2 and all(x["CompletedJourneys"]>=1 for x in c["children"])
                and len(c["workers"])==2 and all(x["placements"]==1 and x["stage"]=="AwaitingCargo"
                                                   for x in c["workers"]))

    def start_census():
        nonlocal start
        assert os.environ.get("ATHEN_POPULATION_TRIAL")!="1"
        start=sample("normal-population-start")
        assert counts(start["census"])==(50,50,29,29,29,50)
        suite.report["populationOrigin"]=start["census"]["scope"]
        suite.save_report()

    def finish():
        try:
            if start and qa.alive():
                end=sample("normal-population-end")
                if all(c["passed"] for c in suite.report["checks"]):
                    deadline=time.monotonic()+210
                    while not done(end["census"]) and time.monotonic()<deadline:
                        time.sleep(4)
                        end=sample("normal-population-end")
                    data=end["census"]
                    suite.ok(done(data),"Normal population, both children and two loaders complete their journeys",
                             {"counts":counts(data),"residentsOver5m":sum(r["Travelled"]>5 for r in data["residents"]),
                              "childJourneys":[r["CompletedJourneys"] for r in data["children"]],
                              "workers":[[w["stage"],w["placements"]] for w in data["workers"]],
                              "frames":end["frame"]-start["frame"],"seconds":end["hostMonotonic"]-start["hostMonotonic"]})
        except Exception as err:
            suite.ok(False,"Normal population observation completed",repr(err))
        return original_finish()

    suite.finish=finish
    return start_census
