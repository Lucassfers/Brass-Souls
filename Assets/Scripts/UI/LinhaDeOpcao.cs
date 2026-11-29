using System;
using TMPro;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;

// Linha "Nome      <  Valor  >": setas esquerda/direita (teclado ou controle) trocam o valor;
// com o mouse, clicar na metade esquerda volta e na direita avança.
public class LinhaDeOpcao : Selectable, IPointerClickHandler, ISubmitHandler
{
    public TMP_Text nome;
    public TMP_Text valor;
    public Graphic realce;
    public Color corNormal = Color.white;
    public Color corRealce = Color.white;
    public Func<string> ler;
    public Action<int> mudar;

    public void Atualizar()
    {
        if (valor && ler != null) valor.text = "<   " + ler() + "   >";
    }

    void Mudar(int direcao)
    {
        mudar?.Invoke(direcao);
        Atualizar();
        AudioDoJogo.TocarUI(AudioDoJogo.SomDeUI.Confirmar);
    }

    public override void OnMove(AxisEventData evento)
    {
        if (evento.moveDir == MoveDirection.Left) { Mudar(-1); return; }
        if (evento.moveDir == MoveDirection.Right) { Mudar(1); return; }
        base.OnMove(evento);
    }

    public void OnPointerClick(PointerEventData evento)
    {
        if (evento.button != PointerEventData.InputButton.Left) return;
        RectTransformUtility.ScreenPointToLocalPointInRectangle((RectTransform)transform, evento.position, evento.pressEventCamera, out Vector2 local);
        Mudar(local.x < ((RectTransform)transform).rect.center.x ? -1 : 1);
    }

    public void OnSubmit(BaseEventData evento) => Mudar(1);

    // Mouse em cima seleciona: assim só uma linha fica realçada, venha a navegação do mouse ou do controle.
    public override void OnPointerEnter(PointerEventData evento)
    {
        base.OnPointerEnter(evento);
        AudioDoJogo.TocarUI(AudioDoJogo.SomDeUI.Navegar);
        if (EventSystem.current) EventSystem.current.SetSelectedGameObject(gameObject);
    }

    public override void OnSelect(BaseEventData evento)
    {
        base.OnSelect(evento);
        if (!(evento is PointerEventData)) AudioDoJogo.TocarUI(AudioDoJogo.SomDeUI.Navegar);
    }

    protected override void DoStateTransition(SelectionState estado, bool instantaneo)
    {
        bool ativo = estado == SelectionState.Highlighted || estado == SelectionState.Selected || estado == SelectionState.Pressed;
        Color cor = ativo ? corRealce : corNormal;
        if (nome) nome.color = cor;
        if (valor) valor.color = cor;
        if (realce) realce.color = ativo ? new Color(corRealce.r, corRealce.g, corRealce.b, .7f) : Color.clear;
    }
}
