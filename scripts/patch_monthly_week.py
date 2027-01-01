from pathlib import Path
import re

def patch_app(app_path):
    path = Path(app_path)
    source = path.read_text(encoding="utf-8")

    anchor = "  const WEEKLY_GOALS = new Set(['keyboard','badminton','juggling','photography','speaking','editing','newspaper','swimming','selfdefence','silence','bodylanguage','pullups','runclub','useless']);"
    helpers = """
  function isGoalScheduledInMonth(goal, month) {
    const plan = getGoalPlan(goal);
    return plan.month === 'all' || Number(plan.month) === Number(month);
  }
  function isYearLongGoal(goal) {
    return getGoalPlan(goal).month === 'all';
  }
  function isWeekScheduledInSelectedWeek(plan, week) {
    if (plan.week === 'alternate') return Number(week) % 2 === 1;
    return plan.week === 'all' || Number(plan.week) === Number(week);
  }
"""
    if "function isGoalScheduledInMonth" not in source:
        if anchor not in source:
            raise SystemExit("Could not find the existing weekly-goal defaults")
        source = source.replace(anchor, anchor + "\n" + helpers.rstrip(), 1)

    # Newspaper reading is a one-off goal, not a weekly routine.
    source = source.replace(
        "const WEEKLY_GOALS = new Set(['keyboard','badminton','juggling','photography','speaking','editing','newspaper','swimming','selfdefence','silence','bodylanguage','pullups','runclub','useless']);",
        "const WEEKLY_GOALS = new Set(['keyboard','badminton','juggling','photography','speaking','editing','swimming','selfdefence','silence','bodylanguage','pullups','runclub','useless']);",
        1
    )

    old_filter = "    const visibleGoals=goals.filter(g=>{const p=getGoalPlan(g);return p.month==='all'||Number(p.month)===m;});"
    new_filter = "    const visibleGoals=goals.filter(g=>isGoalScheduledInMonth(g,m));"
    if old_filter in source:
        source = source.replace(old_filter, new_filter, 1)
    elif new_filter not in source:
        raise SystemExit("Could not find the weekly planner's month filter")

    count_anchor = "    const visibleGoals=goals.filter(g=>isGoalScheduledInMonth(g,m));"
    if "const yearRoundCount=visibleGoals.filter" not in source:
        source = source.replace(
            count_anchor,
            count_anchor + "\n    const yearRoundCount=visibleGoals.filter(isYearLongGoal).length;\n    const monthFocusCount=visibleGoals.length-yearRoundCount;",
            1
        )

    old_weekly = '<small>${esc(g.cadence)}</small></div><button class="tiny-action roadmap-week-move"'
    new_weekly = """<small>${g.id==='newspaper'?'One-off':esc(g.cadence)} <span class="week-scope-tag ${isYearLongGoal(g) ? 'year-round' : 'month-focus'}">${isYearLongGoal(g) ? 'YEAR-LONG' : monthName(m).toUpperCase() + ' FOCUS'}</span></small></div><button class="tiny-action roadmap-week-move\""""
    if old_weekly in source:
        source = source.replace(old_weekly, new_weekly, 1)
    elif "week-scope-tag" not in source:
        raise SystemExit("Could not find the weekly goal-card cadence element")

    old_note = "Choose a week. Drag a goal onto a weekday to change its anchor day."
    new_note = "This month: ${monthFocusCount} focus goals · ${yearRoundCount} year-long routines. Later-month goals stay hidden."
    if old_note in source:
        source = source.replace(old_note, new_note, 1)
    elif "focus goals" not in source:
        raise SystemExit("Could not find the weekly planner's helper text")

    old_footer = "Every-week goals appear in each week. Daily goals appear every day. Use the Move button when drag-and-drop is unavailable."
    new_footer = "The week shows only goals active in this month, plus routines that run throughout the year. Use Move to change a goal's month, week or anchor day."
    source = source.replace(old_footer, new_footer, 1)


    # Keep year-long routines visible on the roadmap, never behind a collapsed disclosure.
    pool_pattern = re.compile(r'<details class="roadmap-year-pool"><summary>.*?</summary>', re.S)
    replacement = '<section class="roadmap-year-pool roadmap-year-pool-visible"><div class="roadmap-year-pool-head"><span><strong>Year-long routines</strong><small>Visible in every month of 2027</small></span><span class="chip amber">Always active</span></div>'
    source, count = pool_pattern.subn(replacement, source, count=1)
    if count != 1:
        raise RuntimeError("Could not replace the collapsed year-long routine disclosure")
    pool_start = source.find('class="roadmap-year-pool roadmap-year-pool-visible"')
    pool_end = source.find('</details>', pool_start)
    if pool_start < 0 or pool_end < 0:
        raise RuntimeError("Could not find the year-long routine section closing tag")
    source = source[:pool_end] + '</section>' + source[pool_end + len('</details>'):]

    # Photography is a January focus by default, with fortnightly cadence.
    source = source.replace(
        "selfdefence:3,socialchallenge:3,oldfriend:0,gift:2,haircut:0,useless:4",
        "newspaper:0,photography:0,selfdefence:3,socialchallenge:3,oldfriend:0,gift:2,haircut:0,useless:4",
        1
    )
    source = source.replace(
        "const defaultWeek=WEEKLY_GOALS.has(id)?'all':1;\n    return {month:defaultMonth,week:defaultWeek,day:DEFAULT_PLAN_DAYS[id]||'Saturday',...saved};",
        "const defaultWeek=id==='photography'?'alternate':(WEEKLY_GOALS.has(id)?'all':1);\n    const plan={month:defaultMonth,week:defaultWeek,day:DEFAULT_PLAN_DAYS[id]||'Saturday',...saved};\n    if(id==='photography' && saved.weekExplicit!==true) plan.week='alternate';\n    if(id==='newspaper') {\n      if(plan.month==='all') plan.month=0;\n      if(plan.week==='all'||plan.week==='alternate') plan.week=1;\n      if(plan.day==='Every day') plan.day='Saturday';\n    }\n    return plan;",
        1
    )
    # Avoid a nested JavaScript template string when rewriting the human-readable label.
    source = re.sub(
        r"function planWeekLabel\(value\) \{[^\n]+\}",
        "function planWeekLabel(value) { return value==='all'?'Every week':value==='alternate'?'Every other week':'Week '+value; }",
        source,
        count=1
    )
    source = source.replace(
        "function updateGoalPlan(goalId, field, value) {\n    const current=getGoalPlan(goalId);",
        "function updateGoalPlan(goalId, field, value) {\n    if(goalId==='newspaper' && field==='month' && value==='all'){toast('Newspaper reading is a one-off goal. Choose one month.');return;}\n    const current=getGoalPlan(goalId);",
        1
    )

    source = source.replace(
        "const next={...current,[field]:field==='month'&&value!=='all'?Number(value):field==='week'&&value!=='all'?Number(value):value};",
        "const next={...current,[field]:field==='month'&&value!=='all'?Number(value):field==='week'&&value!=='all'&&value!=='alternate'?Number(value):value};\n    if(field==='month') next.monthExplicit=true;\n    if(field==='week') next.weekExplicit=true;\n    if(field==='day') next.dayExplicit=true;",
        1
    )
    source = source.replace(
        "const monthOptions=[['all','All year'],...window.SQ_MONTHS.map((name,i)=>[String(i),`${name} 2027`])];",
        "const monthOptions=g.id==='newspaper'?window.SQ_MONTHS.map((name,i)=>[String(i),name+' 2027']):[['all','All year'],...window.SQ_MONTHS.map((name,i)=>[String(i),name+' 2027'])];",
        1
    )
    source = source.replace(
        "const monthOptions=[['all','All year'],...window.SQ_MONTHS.map((name,i)=>[i,name])];",
        "const monthOptions=g.id==='newspaper'?window.SQ_MONTHS.map((name,i)=>[i,name]):[['all','All year'],...window.SQ_MONTHS.map((name,i)=>[i,name])];",
        1
    )
    source = source.replace(
        "const dayOptions=[...PLAN_DAYS.map(day=>[day,day]),['Every day','Every day']];",
        "const dayOptions=g.id==='newspaper'?PLAN_DAYS.map(day=>[day,day]):[...PLAN_DAYS.map(day=>[day,day]),['Every day','Every day']];"
    )
    old_options = "weekOptions=[['all','Every week'],[1,'Week 1'],[2,'Week 2'],[3,'Week 3'],[4,'Week 4'],[5,'Week 5']];"
    new_options = "weekOptions=g.id==='newspaper'?[[1,'Week 1'],[2,'Week 2'],[3,'Week 3'],[4,'Week 4'],[5,'Week 5']]:[['all','Every week'],['alternate','Every other week (1, 3, 5)'],[1,'Week 1'],[2,'Week 2'],[3,'Week 3'],[4,'Week 4'],[5,'Week 5']];"
    if source.count(old_options) != 2:
        raise RuntimeError("Expected two week option lists, found " + str(source.count(old_options)))
    source = source.replace(old_options, new_options)
    source = source.replace(
        "(p.week==='all'||Number(p.week)===selectedWeek)",
        "isWeekScheduledInSelectedWeek(p,selectedWeek)",
        1
    )
    source = source.replace(
        "week:fd.get('week')==='all'?'all':Number(fd.get('week')),day:fd.get('day')};data.goalPlans=",
        "week:fd.get('week')==='all'?'all':fd.get('week')==='alternate'?'alternate':Number(fd.get('week')),day:fd.get('day'),monthExplicit:true,weekExplicit:true,dayExplicit:true};data.goalPlans=",
        1
    )
    if "isWeekScheduledInSelectedWeek(p,selectedWeek)" not in source:
        raise RuntimeError("Fortnightly planner filtering was not installed")
    if "Newspaper reading is a one-off goal" not in source or "dayExplicit" not in source:
        raise RuntimeError("One-off newspaper scheduling was not installed")
    weekly_set = re.search(r"const WEEKLY_GOALS = new Set\((.*?)\);", source)
    if weekly_set and "'newspaper'" in weekly_set.group(1):
        raise RuntimeError("Newspaper reading must not be configured as a weekly routine")
    if "roadmap-year-pool-visible" not in source:
        raise RuntimeError("Year-long goals are not visible on the roadmap")

    # Align the one-off goal's default tracker metadata with its one-time schedule.
    data_path = path.with_name("data.js")
    data_source = data_path.read_text(encoding="utf-8")
    newspaper_pattern = re.compile(r"  \{id:'newspaper',n:11,.*?\},", re.S)
    newspaper_row = """  {id:'newspaper',n:11,title:'Read the full newspaper',cat:'Personal development',type:'newspaper',target:1,unit:'complete edition',cover:'📰',desc:'Read one complete edition of your chosen newspaper as a one-off experience. Track the sections you read and any unfamiliar words.',cadence:'One-off · one complete edition',finish:'Read one full edition and save a short summary or reflection.',next:'Choose your newspaper, configure its sections and read one complete edition.',weekly:['Read one full edition','Record unfamiliar words and a short summary'],milestones:[['Jan','Read one complete edition and save a short reflection']]},"""
    data_source, data_count = newspaper_pattern.subn(newspaper_row, data_source, count=1)
    if data_count != 1:
        raise RuntimeError("Could not update the newspaper goal's one-off tracker metadata")
    if "target:1,unit:'complete edition'" not in data_source:
        raise RuntimeError("One-off newspaper target was not written")
    data_path.write_text(data_source, encoding="utf-8")

    path.write_text(source, encoding="utf-8")
