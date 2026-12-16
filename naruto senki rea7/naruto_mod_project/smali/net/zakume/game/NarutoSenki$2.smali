.class Lnet/zakume/game/NarutoSenki$2;
.super Landroid/os/Handler;
.source "NarutoSenki.java"


# annotations
.annotation system Ldalvik/annotation/EnclosingMethod;
    value = Lnet/zakume/game/NarutoSenki;->initHandler()V
.end annotation

.annotation system Ldalvik/annotation/InnerClass;
    accessFlags = 0x0
    name = null
.end annotation


# instance fields
.field final synthetic this$0:Lnet/zakume/game/NarutoSenki;


# direct methods
.method constructor <init>(Lnet/zakume/game/NarutoSenki;)V
    .locals 0

    .prologue
    .line 1
    iput-object p1, p0, Lnet/zakume/game/NarutoSenki$2;->this$0:Lnet/zakume/game/NarutoSenki;

    .line 206
    invoke-direct {p0}, Landroid/os/Handler;-><init>()V

    return-void
.end method

.method static synthetic access$0(Lnet/zakume/game/NarutoSenki$2;)Lnet/zakume/game/NarutoSenki;
    .locals 1

    .prologue
    .line 206
    iget-object v0, p0, Lnet/zakume/game/NarutoSenki$2;->this$0:Lnet/zakume/game/NarutoSenki;

    return-object v0
.end method


# virtual methods
.method public handleMessage(Landroid/os/Message;)V
    .locals 7
    .param p1, "msg"    # Landroid/os/Message;

    .prologue
    const/4 v6, -0x2

    .line 212
    iget v2, p1, Landroid/os/Message;->what:I

    packed-switch v2, :pswitch_data_0

    .line 291
    :cond_0
    :goto_0
    invoke-super {p0, p1}, Landroid/os/Handler;->handleMessage(Landroid/os/Message;)V

    .line 292
    return-void

    .line 215
    :pswitch_0
    iget-object v2, p0, Lnet/zakume/game/NarutoSenki$2;->this$0:Lnet/zakume/game/NarutoSenki;

    invoke-static {v2}, Lnet/youmi/android/spot/SpotManager;->getInstance(Landroid/content/Context;)Lnet/youmi/android/spot/SpotManager;

    move-result-object v2

    .line 216
    iget-object v3, p0, Lnet/zakume/game/NarutoSenki$2;->this$0:Lnet/zakume/game/NarutoSenki;

    new-instance v4, Lnet/zakume/game/NarutoSenki$2$1;

    invoke-direct {v4, p0}, Lnet/zakume/game/NarutoSenki$2$1;-><init>(Lnet/zakume/game/NarutoSenki$2;)V

    .line 215
    invoke-virtual {v2, v3, v4}, Lnet/youmi/android/spot/SpotManager;->showSpotAds(Landroid/content/Context;Lnet/youmi/android/spot/SpotDialogListener;)V

    goto :goto_0

    .line 238
    :pswitch_1
    iget-object v2, p0, Lnet/zakume/game/NarutoSenki$2;->this$0:Lnet/zakume/game/NarutoSenki;

    invoke-static {v2}, Lnet/zakume/game/NarutoSenki;->access$1(Lnet/zakume/game/NarutoSenki;)Lnet/youmi/android/banner/AdView;

    move-result-object v2

    if-nez v2, :cond_0

    .line 241
    iget-object v2, p0, Lnet/zakume/game/NarutoSenki$2;->this$0:Lnet/zakume/game/NarutoSenki;

    new-instance v3, Lnet/youmi/android/banner/AdView;

    iget-object v4, p0, Lnet/zakume/game/NarutoSenki$2;->this$0:Lnet/zakume/game/NarutoSenki;

    sget-object v5, Lnet/youmi/android/banner/AdSize;->SIZE_320x50:Lnet/youmi/android/banner/AdSize;

    invoke-direct {v3, v4, v5}, Lnet/youmi/android/banner/AdView;-><init>(Landroid/content/Context;Lnet/youmi/android/banner/AdSize;)V

    invoke-static {v2, v3}, Lnet/zakume/game/NarutoSenki;->access$2(Lnet/zakume/game/NarutoSenki;Lnet/youmi/android/banner/AdView;)V

    .line 244
    iget-object v2, p0, Lnet/zakume/game/NarutoSenki$2;->this$0:Lnet/zakume/game/NarutoSenki;

    invoke-static {v2}, Lnet/zakume/game/NarutoSenki;->access$1(Lnet/zakume/game/NarutoSenki;)Lnet/youmi/android/banner/AdView;

    move-result-object v2

    new-instance v3, Lnet/zakume/game/NarutoSenki$2$2;

    invoke-direct {v3, p0}, Lnet/zakume/game/NarutoSenki$2$2;-><init>(Lnet/zakume/game/NarutoSenki$2;)V

    invoke-virtual {v2, v3}, Lnet/youmi/android/banner/AdView;->setAdListener(Lnet/youmi/android/banner/AdViewListener;)V

    .line 263
    iget-object v2, p0, Lnet/zakume/game/NarutoSenki$2;->this$0:Lnet/zakume/game/NarutoSenki;

    invoke-static {v2}, Lnet/zakume/game/NarutoSenki;->access$3(Lnet/zakume/game/NarutoSenki;)Landroid/widget/LinearLayout;

    move-result-object v2

    if-nez v2, :cond_1

    .line 264
    iget-object v2, p0, Lnet/zakume/game/NarutoSenki$2;->this$0:Lnet/zakume/game/NarutoSenki;

    new-instance v3, Landroid/widget/LinearLayout;

    iget-object v4, p0, Lnet/zakume/game/NarutoSenki$2;->this$0:Lnet/zakume/game/NarutoSenki;

    invoke-direct {v3, v4}, Landroid/widget/LinearLayout;-><init>(Landroid/content/Context;)V

    invoke-static {v2, v3}, Lnet/zakume/game/NarutoSenki;->access$4(Lnet/zakume/game/NarutoSenki;Landroid/widget/LinearLayout;)V

    .line 265
    iget-object v2, p0, Lnet/zakume/game/NarutoSenki$2;->this$0:Lnet/zakume/game/NarutoSenki;

    invoke-static {v2}, Lnet/zakume/game/NarutoSenki;->access$3(Lnet/zakume/game/NarutoSenki;)Landroid/widget/LinearLayout;

    move-result-object v2

    new-instance v3, Landroid/widget/LinearLayout$LayoutParams;

    .line 266
    invoke-direct {v3, v6, v6}, Landroid/widget/LinearLayout$LayoutParams;-><init>(II)V

    .line 265
    invoke-virtual {v2, v3}, Landroid/widget/LinearLayout;->setLayoutParams(Landroid/view/ViewGroup$LayoutParams;)V

    .line 267
    iget-object v2, p0, Lnet/zakume/game/NarutoSenki$2;->this$0:Lnet/zakume/game/NarutoSenki;

    invoke-static {v2}, Lnet/zakume/game/NarutoSenki;->access$3(Lnet/zakume/game/NarutoSenki;)Landroid/widget/LinearLayout;

    move-result-object v2

    iget-object v3, p0, Lnet/zakume/game/NarutoSenki$2;->this$0:Lnet/zakume/game/NarutoSenki;

    invoke-static {v3}, Lnet/zakume/game/NarutoSenki;->access$1(Lnet/zakume/game/NarutoSenki;)Lnet/youmi/android/banner/AdView;

    move-result-object v3

    invoke-virtual {v2, v3}, Landroid/widget/LinearLayout;->addView(Landroid/view/View;)V

    .line 270
    :cond_1
    invoke-static {}, Lnet/zakume/game/NarutoSenki;->getContext()Landroid/content/Context;

    move-result-object v2

    .line 271
    const-string v3, "window"

    .line 270
    invoke-virtual {v2, v3}, Landroid/content/Context;->getSystemService(Ljava/lang/String;)Ljava/lang/Object;

    move-result-object v0

    check-cast v0, Landroid/view/WindowManager;

    .line 272
    .local v0, "mWindowManager":Landroid/view/WindowManager;
    new-instance v1, Landroid/view/WindowManager$LayoutParams;

    invoke-direct {v1}, Landroid/view/WindowManager$LayoutParams;-><init>()V

    .line 273
    .local v1, "mWmParams":Landroid/view/WindowManager$LayoutParams;
    const/16 v2, 0x28

    iput v2, v1, Landroid/view/WindowManager$LayoutParams;->flags:I

    .line 275
    iput v6, v1, Landroid/view/WindowManager$LayoutParams;->height:I

    .line 276
    iput v6, v1, Landroid/view/WindowManager$LayoutParams;->width:I

    .line 277
    const/16 v2, 0x3eb

    iput v2, v1, Landroid/view/WindowManager$LayoutParams;->type:I

    .line 278
    const/high16 v2, 0x3f800000    # 1.0f

    iput v2, v1, Landroid/view/WindowManager$LayoutParams;->alpha:F

    .line 279
    const/4 v2, 0x1

    iput v2, v1, Landroid/view/WindowManager$LayoutParams;->format:I

    .line 280
    const/16 v2, 0x31

    iput v2, v1, Landroid/view/WindowManager$LayoutParams;->gravity:I

    .line 281
    iget-object v2, p0, Lnet/zakume/game/NarutoSenki$2;->this$0:Lnet/zakume/game/NarutoSenki;

    invoke-static {v2}, Lnet/zakume/game/NarutoSenki;->access$3(Lnet/zakume/game/NarutoSenki;)Landroid/widget/LinearLayout;

    move-result-object v2

    invoke-interface {v0, v2, v1}, Landroid/view/WindowManager;->addView(Landroid/view/View;Landroid/view/ViewGroup$LayoutParams;)V

    goto/16 :goto_0

    .line 212
    nop

    :pswitch_data_0
    .packed-switch 0x2
        :pswitch_0
        :pswitch_1
    .end packed-switch
.end method
