import type { LockerDetail, StationData } from './lockerApi';

export function lockerSizes(details: LockerDetail[]) {
    const order = ['XS', 'S', 'M', 'L', 'XL', 'XXL'];
    const rank = (size: string) => order.includes(size) ? order.indexOf(size) : order.length;
    return [...new Set(details.map(d => d.size).filter(Boolean))]
        .sort((a, b) => rank(a) - rank(b) || a.localeCompare(b));
}

// 未回報的櫃況不能計為已滿。
export function countEmpty(details: LockerDetail[]) {
    const known = details.filter(d => d.empty != null);
    if (!known.length) return null;
    return known.reduce((sum, d) => sum + (d.empty ?? 0), 0);
}

export function stationKey(station: StationData) {
    return station.type + ':' + station.station;
}
