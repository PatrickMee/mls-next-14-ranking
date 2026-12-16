"""Optional offline workbook. Run python phase6/workbook.py OUTPUT.xlsx with XlsxWriter."""
import csv
import sys
from pathlib import Path

import xlsxwriter


def data(name, **filters):
    with Path(__file__).with_name(name+'.csv').open(encoding='utf-8') as source:
        return [r for r in csv.DictReader(source) if all(r[k]==v for k,v in filters.items())]


def workbook(path):
    book = xlsxwriter.Workbook(path, {'strings_to_formulas':False, 'strings_to_urls':False})
    book.set_properties({'title':'U13 Homegrown | When to publish a rank', 'author':'MLS NEXT ranking project'})
    navy, teal, blue, amber = '#102D48', '#006D66', '#EDF4F9', '#FFF1CA'
    def style(bg, fg=navy, size=11, **kw):
        return book.add_format(dict(font_name='Calibri',font_size=size,font_color=fg,
                                    bg_color=bg,valign='vcenter',**kw))
    heading = style(navy,'white',18,bold=True,indent=1)
    note = style(blue,indent=1,text_wrap=True)
    section = style(teal,'white',12,bold=True,indent=1)
    header = style(teal,'white',10,bold=True,align='center',text_wrap=True)
    highlight = style(amber,indent=1,text_wrap=True,bold=True)
    fmt = {}
    for i,bg in enumerate(['#FFFFFF','#F2F7F9',amber]):
        for kind,number in [('s','General'),('n','General'),('p','0.0%'),('d','+0.0;-0.0;0.0')]:
            fmt[i,kind] = style(bg,align='left' if kind=='s' else 'center',
                                indent=int(kind=='s'),num_format=number)
    def banner(sheet,row,last,text,form=note,height=32):
        sheet.set_row(row,height)
        sheet.merge_range(row,0,row,last,text,form)
    def page(name,title,subtitle,widths):
        ws=book.add_worksheet(name)
        ws.set_zoom(90)
        ws.hide_gridlines(2)
        ws.set_tab_color(teal if name!='Read first' else navy)
        ws.set_landscape()
        ws.fit_to_pages(1,0)
        ws.set_margins(.25,.25,.5,.5)
        ws.set_footer('&LU13 Homegrown    /    Phases 6B and 6C&R&P  /  &N')
        for col,width in enumerate(widths):
            ws.set_column(col,col,width)
        banner(ws,0,len(widths)-1,title,heading,40)
        banner(ws,1,len(widths)-1,subtitle)
        return ws
    def table(ws,top,labels,rows,kinds,mark=lambda r:False,filtered=True):
        assert len(labels)==len(kinds)
        ws.set_row(top,35)
        ws.write_row(top,0,labels,header)
        for i,values in enumerate(rows,top+1):
            assert len(values)==len(kinds)
            ws.set_row(i,20)
            for j,(v,kind) in enumerate(zip(values,kinds)):
                if kind!='s' and v not in (None,'','P'):
                    v=float(v)/(100 if kind=='p' else 1)
                ws.write(i,j,v,fmt[2 if mark(values) else i%2,kind])
        if filtered:
            ws.autofilter(top,0,top+len(rows),len(labels)-1)
            ws.freeze_panes(top+1,1)
            ws.repeat_rows(0,top)

    brief=page('Read first','When should a U13 team get a national rank?',
        'MLS NEXT Homegrown    /    Eligibility review    /    December 13, 2026    /    Research only',[36,14,17,18,18,18])
    brief.fit_to_pages(1,1)
    banner(brief,3,5,'Keep eight games for a public number. Continue testing selective entry at six or seven.',highlight,36)
    banner(brief,5,5,'6B    /    How much does waiting help?',section,26)
    banner(brief,6,5,'A stable team moves at most ten places after five more games, compared with the same field. Seven lost 6.1 percentage points last season and gained 3.7 this season on 54 matched teams. No fixed alternative cleared every test.',height=46)
    banner(brief,8,5,'6C    /    Could some teams qualify earlier?',section,26)
    banner(brief,9,5,'At six or seven games, require five different opponents. Four must each have played four games against other teams. Dropping any single result must leave the team within ten places. At eight, everyone qualifies.',height=45)
    teams=sorted(data('positions',season='2026-27'),key=lambda r:int(r['full_rank']))
    sample=['Sacramento Republic FC','Austin FC','San Jose Earthquakes','Silicon Valley Soccer Academy','LA Galaxy']
    by_team={r['team']:r for r in teams}
    def ranks(r,keys):
        return [r[k] or 'P' for k in keys]
    table(brief,11,['December 13 snapshot','Games','Current 8','Fixed 7','Selective','Fixed 5'],
          [[t,by_team[t]['games'],*ranks(by_team[t],['fixed8','fixed7','early','fixed5'])] for t in sample],
          'snnnnn',lambda v:v[2]!=v[4],False)
    banner(brief,17,5,'P means provisional. All results count. Only teams that qualify receive a number. See Teams for all 135 clubs.')
    banner(brief,19,5,'Why keep testing?',section,26)
    banner(brief,20,5,'Early qualifiers gained about two weeks. Their displayed numbers moved more as teams joined. Only 38 of 62 current early entries have both follow-ups. Of 14 with only the early result, six stayed within ten places.',height=46)
    banner(brief,22,5,'Source ledgers in the project   /   calibration/archive/league.csv   •   v1/candidate.csv   /   Method and limits in phase6/README.md')

    cuts=page('Cutoffs','6B    /    Fixed game minimums',
        'Exact games and five more. Paired differences use the same teams at each cutoff and eight. Positive values favor the alternative. The archive includes 132 teams and no Fest games.',
        [11,14,14,14,14,15,14,14,14,14,14])
    old=data('summary',season='2025-26',mode='exact')
    new=data('summary',season='2026-27',mode='exact')
    fixed=[[a['policy'][5:],a['stable_pct'],a['gain_pp'],a['large_pct'],a['dec13'],b['stable_pct'],
            b['observed'],b['pairs'],b['gain_pp'],b['large_pct'],b['dec13']] for a,b in zip(old,new,strict=True)]
    table(cuts,3,['Games','25/26 stable','25/26 vs 8 (pp)','25/26 >20 places','Dec 2025 eligible',
          '26/27 stable','26/27 observed','26/27 pairs','26/27 vs 8 (pp)','26/27 >20 places','Dec 2026 eligible'],
          fixed,'npdpnpnndpn',lambda v:v[0]=='8',False)
    banner(cuts,14,10,'The amber row is current policy. A percentage point (pp) measures the difference between two percentages. Incomplete follow-ups make the current sample smaller at later cutoffs.')
    chart=book.add_chart({'type':'line'})
    for col,name,color in [(1,'Stable after five games',teal),(11,'Eligible by December 13','#BF6C0D')]:
        values=['Cutoffs',4,col,12,col]
        if col==11:
            for i,r in enumerate(fixed,4):
                cuts.write_number(i,11,int(r[4])/132)
            cuts.set_column(11,11,None,None,{'hidden':True})
            chart.show_hidden_data()
        chart.add_series({'name':name,'categories':['Cutoffs',4,0,12,0],'values':values,
                          'line':{'color':color,'width':2.5},'marker':{'type':'circle','size':5,'fill':{'color':color},'border':{'color':color}}})
    chart.set_title({'name':'2025–26    /    Stability and coverage at each minimum'})
    chart.set_y_axis({'min':0,'max':1,'major_unit':.2,'num_format':'0%'})
    chart.set_x_axis({'name':'Games needed to qualify'})
    chart.set_legend({'position':'bottom'})
    chart.set_size({'width':825,'height':305})
    cuts.insert_chart('B17',chart)
    cuts.print_area('A1:K33')
    cuts.fit_to_pages(1,1)

    policy=page('Early entry','6C    /    Only teams whose entry changed',
        'Each row compares the same teams at first qualification and at eight games. Results use the first day reaching at least five more games. The amber rows show the primary rule.',
        [24,14,11,12,13,13,13,13,13,13,13])
    names={'early':'All three checks','schedule':'Schedule only','omission':'Remove one only',
           'seven_only':'First test at 7','strict':'Strict through 9'}
    variants=[[names[r['policy']],r['season'],r['pairs'],r['candidate_stable'],r['eight_stable'],
               r['gain_pp'],r['low_pp'],r['high_pp'],r['large_change_pp'],r['display_gain_pp'],r['median_days_saved']]
              for r in data('subsets',subset='early') if r['policy']!='strict']
    table(policy,3,['Entry rule','Season','Pairs','Stable early','Stable at 8','Change (pp)','95% low (pp)','95% high (pp)',
         '>20 change (pp)','Display change (pp)','Days saved (median)'],variants,'ssnnndddddn',lambda v:v[0]==names['early'])
    banner(policy,13,10,'The first change column measures stability on the same field. Display change measures stability of numbered positions as teams qualify. For both, positive values favor early admission.')
    banner(policy,15,10,'A negative change in moves over 20 places is preferable. The 95% ranges are descriptive. Teams share schedules, and the incomplete season favors teams with enough games for both comparisons.')
    banner(policy,17,10,'Selection beat the expected change from randomly admitting the same number within game count and rank fifth by 1.4 points in 2025–26 and 10.0 in 2026–27. Small groups limit confidence.')

    team=page('Teams','All 135 teams    /    December 13, 2026',
        'P means provisional. Each column numbers only qualifying teams. Amber rows show the three currently provisional teams. Selective means passing all three checks at six or seven or qualifying at eight.',
        [38,10,12,12]+[10]*8)
    keys=['fixed8','early']+[f'fixed{n}' for n in range(4,13) if n!=8]
    table(team,3,['Team','Games','Current 8','Selective']+[k[5:]+' games' for k in keys[2:]],
          [[r['team'],r['games'],*ranks(r,keys)] for r in teams],'s'+'n'*11,lambda v:v[2]=='P')

    pilot=page('Early entrants','Early qualifiers    /    Follow-up status',
        'Moves are absolute places. Partial means only the early check has finished. Pending means neither check has finished. A blank date means the team has yet to reach eight games.',
        [37,12,11,16,16,13,13,13,14,14])
    fields='team season count date eight_date status early_move eight_move early_display_move eight_display_move'.split()
    table(pilot,3,['Team','Season','Entry games','Early date','Eight date','Status','Early move','At 8 move','Early display move','At 8 display move'],
          [[r[k] for k in fields] for r in data('pilot')],'ssnsssnnnn',lambda v:v[5]!='complete')
    checks=page('Match day checks','Why a team qualified    /    2026–27',
        'Check on days a team finishes with six or seven games. Five different opponents are required. Four must have four other games each. Maximum movement after dropping one result must be ten or less.',
        [37,11,16,13,15,15,13,14,16])
    first={r['team']:r['date'] for r in data('pilot',season='2026-27')}
    def reason(row):
        if row['team'] in first and first[row['team']]<row['date']:
            return 'In already'
        if row['screen']=='True':
            return 'Enter now'
        return 'Wait'
    rows=[[r['team'],r['count'],r['date'],r['distinct'],r['established'],r['max_shift'],
           'Yes' if r['screen']=='True' else 'No',reason(r),r['other_ppg']]
          for r in data('evidence',season='2026-27') if r['count'] in ('6','7')]
    rows.sort(key=lambda r:(r[0],r[1]))
    table(checks,3,['Team','Games','Match date','Different rivals','Rivals with 4+ other games','Max shift (places)',
           'Pass today','Decision','Rival points per game¹'],rows,'snsnnnssn',lambda v:v[7]=='Enter now')
    banner(checks,len(rows)+5,8,'¹ Points per game exclude all meetings with the team being checked. Each rival with other results gets one vote. This column is for context only. Blank maximum movement means a refit lost a team.')
    book.close()


if __name__=='__main__':
    workbook(sys.argv[1])
