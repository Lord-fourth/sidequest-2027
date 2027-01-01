from pathlib import Path

def patch_app(app_path):
    path = Path(app_path)
    source = path.read_text(encoding="utf-8")

    anchor = "  const WEEKLY_GOALS = new Set(['keyboard','badminton','juggling','photography','speaking','editing','newspaper','swimming','selfdefence','silence','bodylanguage','pullups','runclub','useless']);"
    helpers = """
  // Month windows for the weekly planner: full-year routines plus goals with defined active phases.
  const GOAL_ACTIVE_MONTHS = {
    keyboard:[0,1,2,3,4,5,6,7,8,9,10,11],
    badminton:[0,1,2,3,4,5,6,7,8,9,10,11],
    juggling:[0,1,2,3,4,5,6,7,8,9,10,11],
    photography:[0,1,2,3,4,5,6,7,8,9,10,11],
    speaking:[0,1,2,3,4,5,6,7,8,9,10,11],
    editing:[0,1,2,3,4,5,6,7,8,9,10,11],
    songs:[0,1,2,3,4,5,6,7,8,9,10,11],
    dances:[0,1,2,3,4,5,6,7,8,9,10,11],
    cafes:[0,1,2,3,4,5,6,7,8,9,10,11],
    newspaper:[0,1,2,3,4,5,6,7,8,9,10,11],
    silence:[0,1,2,3,4,5,6,7,8,9,10,11],
    bodylanguage:[0,1,2,3,4,5,6,7,8,9,10,11],
    steps:[0,1,2,3,4,5,6,7,8,9,10,11],
    pullups:[0,1,2,3,4,5,6,7,8,9,10,11],
    runclub:[0,1,2,3,4,5,6,7,8,9,10,11],
    artists:[0,1,2,3,4,5,6,7,8,9,10,11],
    libraries:[1,4,7,10],
    swimming:[1,2,3,4,5,6,7,8,9,10,11],
    selfdefence:[3,4],
    socialchallenge:[3],
    oldfriend:[0],
    gift:[2],
    haircut:[0],
    useless:[4,5,6],
    story:[3,4,5,6,7,8],
    film:[5,6,7,8,9],
    parks:[0,1,2,3,4,5,6,7,8,9],
    talks:[0,2,4,6,8,10],
    outfits:[0,1,2,3,4,5,6,7,8,9]
  };
  function isGoalScheduledInMonth(goal, month) {
    const saved = data.goalPlans?.[goal.id];
    if (saved && Object.prototype.hasOwnProperty.call(saved, 'month')) {
      return saved.month === 'all' || Number(saved.month) === month;
    }
    const months = GOAL_ACTIVE_MONTHS[goal.id];
    return !months || months.includes(month);
  }
  function isYearLongGoal(goal) {
    const saved = data.goalPlans?.[goal.id];
    if (saved && Object.prototype.hasOwnProperty.call(saved, 'month')) return saved.month === 'all';
    return (GOAL_ACTIVE_MONTHS[goal.id] || Array.from({length:12}, (_, i) => i)).length === 12;
  }
"""
    if "function isGoalScheduledInMonth" not in source:
        if anchor not in source:
            raise SystemExit("Could not find the existing weekly-goal defaults")
        source = source.replace(anchor, anchor + "\n" + helpers.rstrip(), 1)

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
    new_weekly = """<small>${esc(g.cadence)} <span class="week-scope-tag ${isYearLongGoal(g) ? 'year-round' : 'month-focus'}">${isYearLongGoal(g) ? 'YEAR-LONG' : monthName(m).toUpperCase() + ' FOCUS'}</span></small></div><button class="tiny-action roadmap-week-move\""""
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


    # Show year-long routines directly on the roadmap instead of hiding them in a collapsed disclosure.
    old_pool = """<details class="roadmap-year-pool"><summary><span><strong>All-year / unscheduled goals</strong><small>\${allYear.length} goals · recurring or not assigned to a specific month</small></span><span class="chip">Drag from here</span></summary>"""
    new_pool = """<section class="roadmap-year-pool roadmap-year-pool-visible"><div class="roadmap-year-pool-head"><span><strong>Year-long routines</strong><small>\${allYear.length} goals · visible throughout 2027</small></span><span class="chip amber">Always active</span></div>"""
    if old_pool in source:
        source = source.replace(old_pool, new_pool, 1)
    elif "roadmap-year-pool-visible" not in source:
        raise SystemExit("Could not find the collapsed year-long goal pool")

    pool_marker = """<div class="roadmap-pool-goals">\${allYear.map(roadmapGoalChip).join('')||'<div class="roadmap-empty">All goals are assigned to a month.</div>'}</div></div>
      </details>"""
    pool_marker_new = """<div class="roadmap-pool-goals">\${allYear.map(roadmapGoalChip).join('')||'<div class="roadmap-empty">All goals are assigned to a month.</div>'}</div></div>
      </section>"""
    if pool_marker in source:
        source = source.replace(pool_marker, pool_marker_new, 1)
    elif "roadmap-year-pool-visible" in source and "</details>" in source[source.find("roadmap-year-pool-visible"):source.find("roadmap-year-pool-visible")+1500]:
        raise SystemExit("Could not replace the year-long pool closing tag")

    path.write_text(source, encoding="utf-8")
