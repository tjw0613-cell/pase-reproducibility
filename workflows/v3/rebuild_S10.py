"""Rebuild both panels from the submitted source tables. Run with Python, NumPy and Matplotlib."""
from pathlib import Path
import argparse, csv, io, zipfile
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import FormatStrFormatter
here=Path(__file__).resolve().parent
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--data',type=Path,default=here.parent.parent/'05_Data_and_Reproducibility')
parser.add_argument('--out',type=Path,default=here)
opts=parser.parse_args()
opts.out.mkdir(exist_ok=True,parents=True)
def load(n,entry):
    with zipfile.ZipFile(opts.data/f'Supplementary_Data_S{n}.zip') as z:
        return list(csv.DictReader(io.StringIO(z.read(entry).decode('utf-8-sig')),delimiter='\t'))
cohorts=['GSE234933','GSE181919','GSE310797']
calls={r['cohort']:r for r in load(6,'figure_scan/Figure_5E_scan_source.tsv')}
pairs=load(3,'C_empirical/scan/pairs_all.tsv')
inf=load(3,'C_empirical/scan/discordant_pair_influence.tsv')
summary=load(3,'C_empirical/scan/summary_figure_source.tsv')
coefs=[]; tab=[]
for name in cohorts:
    sub=[r for r in pairs if r['cohort']==name]
    assert len(sub)==4560
    both=[r for r in sub if float(r['pooled_q'])<=.05 and float(r['pase_q'])<=.05]
    n=len(both)
    opposite=sum(float(r['pooled_estimate'])*float(r['pase_estimate'])<0 for r in both)
    assert (opposite,n)==(int(calls[name]['both_opposite_coefficient_sign']),int(calls[name]['Both']))
    coefs.append((opposite,n))
    discord=[r for r in inf if r['cohort']==name]
    assert len(discord)==sum(int(calls[name][k]) for k in ['Pooled only','PASE only'])
    tab.append(['A',name,'Opposite signs',n,opposite,100*opposite/n,'','',''])
    for m in ['pooled','pase']:
        q=np.quantile([abs(float(r[f'delta_{m}_largest'])) for r in discord],[.25,.5,.75])
        row,=[r for r in summary if r['cohort']==name and r['method']==m]
        assert np.allclose(q,[float(row[k]) for k in ['p25','median','p75']],atol=1e-12,rtol=0)
        tab.append(['B',name,m,len(discord),'','',*q])
with (opts.out/'Figure_S10_source.tsv').open('w',encoding='utf8',newline='') as f:
    w=csv.writer(f,delimiter='\t')
    w.writerow(['panel','cohort','comparison','pairs','opposite_signs','percent_opposite','p25','median','p75'])
    w.writerows(tab)
plt.rcParams.update({'font.family':'sans-serif','font.sans-serif':['Arial','Liberation Sans','DejaVu Sans'],'font.size':8,
    'axes.spines.top':False,'axes.spines.left':False,'axes.spines.right':False,'pdf.fonttype':42,'svg.fonttype':'none','svg.hashsalt':'PASE_S10_13'})
fig=plt.figure(figsize=(7.09,2.52))
a=fig.add_axes([.127,.215,.347,.555])
b=fig.add_axes([.618,.215,.363,.555])
for ax in [a,b]:
    ax.set_yticks(range(3),labels=cohorts)
    ax.set_ylim(2.46,-.46)
    ax.tick_params(axis='y',length=0,pad=4)
    ax.tick_params(axis='x',length=2.6,width=.6,pad=3)
    ax.spines['bottom'].set_linewidth(.65)
    ax.grid(axis='x',color='#dfe7ed',linewidth=.56)
    ax.set_axisbelow(True)
for x,c in [(.012,'A'),(.505,'B')]:
    fig.text(x,.927,c,fontsize=11,weight='bold',va='center')
fig.text(.30,.925,'Opposite signs among shared calls',fontsize=8.6,fontweight='bold',ha='center',va='center')
fig.text(.797,.925,'Omitting the highest-yield patient',fontsize=8.6,fontweight='bold',ha='center',va='center')
for i,(num,total) in enumerate(coefs):
    v=100*num/total
    a.barh(i,v,height=.37,color='#6657A0',lw=0)
    a.text(v+.15,i,f'{v:.1f}%',va='center',fontsize=7.7,color='#30295a',ha='left',fontweight='bold')
    a.text(.03,i-.33,f'{num:,} of {total:,}',va='center',ha='left',fontsize=7.3,color='#394857',bbox=dict(facecolor='white',edgecolor='none',pad=.15))
a.set_xlim(0,10)
a.set_xticks(range(0,11,2))
a.set_xlabel('Gene pairs (%)',labelpad=4)
for i,name in enumerate(cohorts):
    for m,dy,c,lab,mk in [('pooled',-.118,'#B85920','Pooled','o'),('pase',.118,'#2474A6','PASE','s')]:
        low,med,high=next(r[6:] for r in tab if r[0]=='B' and r[1]==name and r[2]==m)
        b.errorbar(med,i+dy,xerr=[[med-low],[high-med]],fmt=mk,color=c,lw=1.4,ms=4.1,label=lab if i==0 else None)
b.set_xlim(-.001,.050)
b.set_xticks([.00,.01,.02,.03,.04,.05])
b.xaxis.set_major_formatter(FormatStrFormatter('%.2f'))
b.set_xlabel('Absolute change in correlation',labelpad=4)
b.legend(loc='center',ncol=2,bbox_to_anchor=(.5,1.11),fontsize=7.5,frameon=False,handlelength=1.3,columnspacing=1.6,handletextpad=.25)
fig.savefig(opts.out/'Figure_S10.pdf',metadata={'CreationDate':None})
fig.savefig(opts.out/'Figure_S10.svg',metadata={'Date':None})
fig.savefig(opts.out/'Figure_S10.png',dpi=440)
plt.close(fig)
print(coefs)

