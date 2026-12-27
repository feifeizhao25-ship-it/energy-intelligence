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
            <Image src={src} alt={alt} width={1280} height={720} className="aspect-video max-h-72 w-full object-cover object-top" />
            <figcaption className="bg-[var(--navy)] px-4 py-3 text-sm font-semibold text-white">{caption}</figcaption>
        </figure>
    );
}
