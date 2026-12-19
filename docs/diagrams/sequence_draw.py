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
diagram('sequence_transfer',['Khách hàng','HTTP + Service','CSDL','Thu ngân'],[
 (0,1,'Tạo yêu cầu chuyển khoản',False),(1,2,'Lưu PENDING và mã tham chiếu',False),
 (1,0,'Hiển thị QR để đối chiếu',True),(3,1,'Mở giao dịch chờ, đối chiếu mã và số tiền',False),
 (3,1,'Xác nhận thành công hoặc thất bại',False),(1,2,'Ghi kết quả và trạng thái đơn',False),
 (1,3,'Trả kết quả đã lưu',True),(0,1,'Làm mới trạng thái',False),
 (1,0,'Hiển thị kết quả',True)])
