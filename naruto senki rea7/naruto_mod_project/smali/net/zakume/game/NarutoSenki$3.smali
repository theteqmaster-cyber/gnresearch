.class Lnet/zakume/game/NarutoSenki$3;
.super Ljava/lang/Object;
.source "NarutoSenki.java"

# interfaces
.implements Ljava/lang/Runnable;


# annotations
.annotation system Ldalvik/annotation/EnclosingMethod;
    value = Lnet/zakume/game/NarutoSenki;->showTipsInUiThread(Ljava/lang/String;I)V
.end annotation

.annotation system Ldalvik/annotation/InnerClass;
    accessFlags = 0x0
    name = null
.end annotation


# instance fields
.field private final synthetic val$duartion:I

.field private final synthetic val$str:Ljava/lang/String;


# direct methods
.method constructor <init>(Ljava/lang/String;I)V
    .locals 0

    .prologue
    .line 1
    iput-object p1, p0, Lnet/zakume/game/NarutoSenki$3;->val$str:Ljava/lang/String;

    iput p2, p0, Lnet/zakume/game/NarutoSenki$3;->val$duartion:I

    .line 305
    invoke-direct {p0}, Ljava/lang/Object;-><init>()V

    return-void
.end method


# virtual methods
.method public run()V
    .locals 3

    .prologue
    .line 309
    invoke-static {}, Lnet/zakume/game/NarutoSenki;->getContext()Landroid/content/Context;

    move-result-object v0

    iget-object v1, p0, Lnet/zakume/game/NarutoSenki$3;->val$str:Ljava/lang/String;

    iget v2, p0, Lnet/zakume/game/NarutoSenki$3;->val$duartion:I

    invoke-static {v0, v1, v2}, Landroid/widget/Toast;->makeText(Landroid/content/Context;Ljava/lang/CharSequence;I)Landroid/widget/Toast;

    move-result-object v0

    invoke-virtual {v0}, Landroid/widget/Toast;->show()V

    .line 310
    return-void
.end method
