import Image from 'next/image';

export function HeroBanner({
    src,
    alt,
    caption,
}: {
    src: string;
    alt: string;
    caption: string;
}) {
    return (
        <figure className="overflow-hidden rounded-2xl border border-[var(--line)] bg-[var(--navy)]">
            <Image src={src} alt={alt} width={1280} height={720} className="h-44 w-full object-cover md:h-56" />
            <figcaption className="px-4 py-3 text-sm font-semibold text-white">{caption}</figcaption>
        </figure>
    );
}
