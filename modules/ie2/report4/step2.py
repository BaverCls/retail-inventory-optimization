from sim import *
# operator rule fitted on 2008 pre-test product-level data
d8=s[(s.ts>="2008-01-01")&(s.ts<TEST0)&s["Ürün ID"].isin(pids)]
g=d8.groupby(["ts","Ürün ID"]).agg(arr=("Varış stoku","sum"),add=("Eklenen","sum"),end=("Ziyaret sonu stok","sum"),capnom=("Slot kapasitesi","sum")).reset_index()
g["ref"]=g["add"]>0
s_op={};S_op={};acc={}
for p in pids:
    q=g[g["Ürün ID"]==p]
    S_op[p]=q[q.ref].end.quantile(0.75)
    cands=np.unique(q.arr)
    best=max(cands,key=lambda t: ((q.arr<=t)==q.ref).mean())
    s_op[p]=best; acc[p]=((q.arr<=best)==q.ref).mean()
OP=pd.DataFrame({"name":P.name,"s_op":s_op,"S_op":S_op,"acc":acc,"capnom_tot":P.cap*P.obs_slots,"capphys_tot":P.cap_phys*P.obs_slots})
print(OP.round(2).to_string()); print("mean rule accuracy",np.mean(list(acc.values())).round(3))
OP.to_csv("op_rule.csv")
tv=list(TT[1:])
h=simulate(P.obs_slots.values,P.cap.values,tv,"fill",hist=True)
o=simulate(np.ones(len(pids)),OP.S_op.values,tv,"op",s_lvl=OP.s_op.values)
f_nom=simulate(P.obs_slots.values,P.cap.values,tv,"fill")
f_phys=simulate(P.obs_slots.values,P.cap_phys.values,tv,"fill")
for n_,x in [("S0 hist replay",h),("S0 operator-rule model",o),("observed alloc fill nominal",f_nom),("observed alloc fill phys",f_phys)]:
    print(n_, {k:round(v,1) if isinstance(v,float) else v for k,v in x.items() if k!="per_prod"})
# actual
te=s[s.ts>=TEST0]; print("ACTUAL sales",te["Satılan (adet)"].sum(),"gp",round(te["Brüt kâr"].sum(),2),"added",te["Eklenen"].sum(),"refill product-visits",(ADDED.loc[test_visits]>0).values.sum())
cmp=pd.DataFrame({"hist":h["per_prod"].sales,"op_model":o["per_prod"].sales,"hist_stock":h["per_prod"].avg_stock,"op_stock":o["per_prod"].avg_stock})
print(cmp.corr().round(3)); print("MAE sales per product",(cmp["hist"]-cmp["op_model"]).abs().mean().round(2))
