/** 不展示未发放的徽章，也不写折扣或会员天数。 */
export default function AchievementsPage() {
    return (
        <main className="mx-auto max-w-3xl px-6 py-16 text-center">
            <h1 className="text-2xl font-black">成就与社区</h1>
            <p className="mt-4 text-sm leading-6 text-slate-600" data-testid="achievements-empty">
                成就和社区内容待审核。这里不展示未核实的徽章、折扣或帖子。
            </p>
        </main>
    );
}
