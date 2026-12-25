import type { StationData } from './lockerApi';
import { STOREASY_BLUE } from './colorUtils';
import mrtIcon from '@/assets/brandLogo/MRT.svg';
import traIcon from '@/assets/brandLogo/TRA.svg';
import krtcIcon from '@/assets/brandLogo/KRTC.svg';
import owlIcon from '@/assets/brandLogo/OWL.svg';
import storeasyIcon from '@/assets/brandLogo/Storeasy.svg';

// 大面積底色使用較深的業者色，讓白色站名和導航文字清楚可讀。
export const providers: Record<StationData['type'], { color: string; icon: string }> = {
    MRT: { color: '#145D83', icon: mrtIcon },
    KRTC: { color: '#BD1824', icon: krtcIcon },
    TRA: { color: '#475569', icon: traIcon },
    OWL: { color: '#E46012', icon: owlIcon },
    Storeasy: { color: STOREASY_BLUE, icon: storeasyIcon }
};
