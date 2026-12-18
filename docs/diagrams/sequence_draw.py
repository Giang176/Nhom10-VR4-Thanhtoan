"""Tạo hai sơ đồ tuần tự (mã nguồn có thể chỉnh)."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from pathlib import Path
out=Path(__file__).parent
def diagram(name,actors,events):
    fig,ax=plt.subplots(figsize=(10,4.7),dpi=160)
    xs=list(range(len(actors)))
    ax.set_xlim(-.5,len(xs)-.5);ax.set_ylim(len(events)+1,-.7);ax.axis('off')
    for x,a in zip(xs,actors):
        ax.text(x,0,a,ha='center',va='center',fontsize=10.5,fontweight='bold',
                bbox=dict(boxstyle='round,pad=.45',facecolor='#E7F2F0',edgecolor='#527579'))
        ax.plot([x,x],[.35,len(events)+.5],linestyle='--',color='#B1C4C5',linewidth=1)
    for i,(fr,to,label,reply) in enumerate(events,1):
        ax.annotate('',xy=(to,i),xytext=(fr,i),arrowprops=dict(arrowstyle='->',color='#365E62',lw=1.4,linestyle='--' if reply else '-'))
        ax.text((fr+to)/2,i-.13,label,ha='center',va='bottom',fontsize=10,
                bbox=dict(facecolor='white',edgecolor='none',pad=1))
    fig.tight_layout(pad=.2);fig.savefig(out/(name+'.png'),bbox_inches='tight',facecolor='white');plt.close(fig)
diagram('sequence_cash',['Khách hàng','HTTP + Service','CSDL','Thu ngân'],[
 (0,1,'POST tạo tiền mặt',False),(1,2,'Khóa đơn, kiểm tra, INSERT PENDING',False),
 (1,0,'Chi tiết PENDING',True),(3,1,'POST xác nhận SUCCESS',False),
 (1,2,'Transaction: SUCCESS + PAID',False),(1,3,'Kết quả đã ghi nhận',True),
 (0,1,'GET làm mới trạng thái',False),(1,0,'SUCCESS / PAID',True)])
diagram('sequence_transfer',['Khách hàng','HTTP + Service','Cổng mock','CSDL'],[
 (0,1,'POST tạo chuyển khoản',False),(1,3,'Tạo Payment PENDING + Gateway',False),
 (1,0,'Thông tin, liên kết QR',True),(0,2,'Xem QR, chọn kết quả demo',False),
 (2,1,'Callback có chữ ký thử nghiệm',False),(1,3,'Xác minh và cập nhật nguyên tử',False),
 (2,0,'Return URL',True),(0,1,'GET kết quả (chỉ đọc)',False)])
